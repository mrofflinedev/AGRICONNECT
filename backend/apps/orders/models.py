import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


class PriceOffer(models.Model):
    OFFER_STATUS_CHOICES = [
        ('PENDING', 'Pending Farmer Review'),
        ('COUNTERED', 'Counter-Offer Sent'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
        ('EXPIRED', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        'marketplace.ProductListing',
        on_delete=models.CASCADE,
        related_name='price_offers'
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='price_offers'
    )
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    offered_price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    counter_price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=OFFER_STATUS_CHOICES, default='PENDING')

    # Offline Sync Idempotency Key
    client_request_id = models.UUIDField(unique=True, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Offer KES {self.offered_price_per_unit}/{self.product.unit} for {self.product.title} by {self.buyer.full_name}"


class Order(models.Model):
    ORDER_TYPE_CHOICES = [
        ('STANDARD', 'Standard Direct Order'),
        ('FORWARD_CONTRACT', 'Pre-Harvest Contract Farming'),
        ('GROUP_BUY', 'Customer Bulk Group-Buy'),
        ('BNPL_INPUT', 'Agro-Input Credit (BNPL)'),
    ]

    STATUS_CHOICES = [
        ('PENDING_PAYMENT', 'Pending Escrow Payment'),
        ('PAID_ESCROW', 'Paid (Held in Escrow)'),
        ('PREPARING', 'Farmer Preparing / Harvesting'),
        ('READY_FOR_PICKUP', 'Ready for Transporter Pickup'),
        ('IN_TRANSIT', 'In Transit'),
        ('DELIVERED', 'Delivered (OTP Verified)'),
        ('COMPLETED', 'Completed & Settled'),
        ('DISPUTED', 'Disputed'),
        ('CANCELLED', 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=25, unique=True, blank=True)
    order_type = models.CharField(max_length=20, choices=ORDER_TYPE_CHOICES, default='STANDARD')

    product = models.ForeignKey(
        'marketplace.ProductListing',
        on_delete=models.PROTECT,
        related_name='orders'
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders'
    )
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_orders'
    )

    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    agreed_unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    # Delivery Destination
    delivery_county = models.ForeignKey('locations.County', on_delete=models.PROTECT, related_name='delivery_orders')
    delivery_sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.PROTECT, related_name='delivery_orders')
    delivery_market_center = models.ForeignKey(
        'locations.MarketCenter',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='delivery_orders'
    )
    delivery_address_notes = models.TextField(blank=True, null=True)

    # Pre-Harvest Contract Farming Schedule
    expected_delivery_date = models.DateField(blank=True, null=True)

    # Offline PWA Background Sync Idempotency Key (prevents duplicate orders on retry)
    client_request_id = models.UUIDField(unique=True, blank=True, null=True)
    created_offline = models.BooleanField(default=False)

    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='PENDING_PAYMENT')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"AGR-{uuid.uuid4().hex[:8].upper()}"
        if not self.total_price:
            self.total_price = (self.agreed_unit_price * self.quantity) + self.delivery_fee
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order_number}: {self.quantity} {self.product.unit} of {self.product.title} ({self.buyer.full_name})"


class GroupBuyPool(models.Model):
    """Allows multiple small buyers/retailers in the same area to pool orders to meet wholesale MOQ."""
    STATUS_CHOICES = [
        ('OPEN', 'Open for Contributors'),
        ('MOQ_REACHED', 'Target MOQ Reached'),
        ('ORDERED', 'Converted to Bulk Order'),
        ('EXPIRED', 'Expired / Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey('marketplace.ProductListing', on_delete=models.CASCADE, related_name='group_buys')
    initiator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='initiated_group_buys')
    target_quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    current_quantity = models.PositiveIntegerField(default=0)
    delivery_sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.CASCADE)
    deadline = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"GroupBuy {self.product.title} ({self.current_quantity}/{self.target_quantity} {self.product.unit})"


class GroupBuyContribution(models.Model):
    pool = models.ForeignKey(GroupBuyPool, on_delete=models.CASCADE, related_name='contributions')
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_buy_contributions')
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    joined_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.buyer.full_name} - {self.quantity} {self.pool.product.unit}"
