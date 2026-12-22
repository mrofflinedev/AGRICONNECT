import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator


class GroupageTrip(models.Model):
    """Consolidated transport pool allowing smallholder farmers in the same ward/sub-county to share one lorry/pickup."""
    STATUS_CHOICES = [
        ('OPEN', 'Open for Farmer Loads'),
        ('FULL', 'Capacity Full'),
        ('IN_TRANSIT', 'En Route to Destination Hub'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='groupage_trips'
    )
    origin_county = models.ForeignKey('locations.County', on_delete=models.PROTECT, related_name='outgoing_groupage_trips')
    origin_sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.PROTECT, related_name='outgoing_groupage_trips')
    origin_market_center = models.ForeignKey(
        'locations.MarketCenter',
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    destination_county = models.ForeignKey('locations.County', on_delete=models.PROTECT, related_name='incoming_groupage_trips')
    destination_hub = models.CharField(max_length=255, help_text="e.g., Wakulima Market Nairobi, Kibuye Market Kisumu")

    total_capacity_kg = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    booked_weight_kg = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    rate_per_kg = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(1)])

    departure_time = models.DateTimeField()
    is_return_load = models.BooleanField(default=False, help_text="True if truck is picking up cargo on a return leg")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def remaining_capacity_kg(self):
        return self.total_capacity_kg - self.booked_weight_kg

    def __str__(self):
        return f"Groupage: {self.origin_sub_county.name} -> {self.destination_hub} ({self.status})"


class DeliveryJob(models.Model):
    STATUS_CHOICES = [
        ('OPEN_FOR_BIDS', 'Open on Transporter Job Board'),
        ('ASSIGNED', 'Assigned to Transporter'),
        ('PICKED_UP', 'Picked Up from Farm'),
        ('IN_TRANSIT', 'In Transit'),
        ('DELIVERED', 'Delivered (OTP & Photo Confirmed)'),
        ('CANCELLED', 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='delivery_jobs'
    )
    transporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='delivery_jobs',
        blank=True,
        null=True
    )
    groupage_trip = models.ForeignKey(
        GroupageTrip,
        on_delete=models.SET_NULL,
        related_name='pooled_deliveries',
        blank=True,
        null=True,
        help_text="Linked if shipped via consolidated groupage transport"
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN_FOR_BIDS')
    pickup_county = models.ForeignKey('locations.County', on_delete=models.PROTECT, related_name='pickup_jobs')
    pickup_location = models.CharField(max_length=255)
    dropoff_county = models.ForeignKey('locations.County', on_delete=models.PROTECT, related_name='dropoff_jobs')
    dropoff_location = models.CharField(max_length=255)

    estimated_weight_kg = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1.00'))
    agreed_transport_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    scheduled_pickup_time = models.DateTimeField(blank=True, null=True)
    actual_pickup_time = models.DateTimeField(blank=True, null=True)
    actual_delivery_time = models.DateTimeField(blank=True, null=True)
    proof_of_delivery_photo = models.ImageField(upload_to='delivery_proofs/', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.status == 'PICKED_UP' and not self.actual_pickup_time:
            self.actual_pickup_time = timezone.now()
        if self.status == 'DELIVERED' and not self.actual_delivery_time:
            self.actual_delivery_time = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Delivery Job ({self.order.order_number}) - {self.status}"


class TransportBid(models.Model):
    """Allows verified transporters to bid on open delivery jobs matching their route."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    delivery_job = models.ForeignKey(DeliveryJob, on_delete=models.CASCADE, related_name='bids')
    transporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transport_bids')
    bid_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    estimated_arrival_hours = models.PositiveIntegerField(default=24)
    notes = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('delivery_job', 'transporter')
        ordering = ['bid_amount']

    def __str__(self):
        return f"Bid KES {self.bid_amount} by {self.transporter.full_name} on {self.delivery_job.order.order_number}"


class TrackingMilestone(models.Model):
    delivery_job = models.ForeignKey(
        DeliveryJob,
        on_delete=models.CASCADE,
        related_name='tracking_milestones'
    )
    milestone_type = models.CharField(max_length=50)
    location_name = models.CharField(max_length=150, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.milestone_type} at {self.timestamp} for Job {self.delivery_job.id}"
