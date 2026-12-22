import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class DisputeTicket(models.Model):
    """Handles order, quality, or escrow disputes mediated by Sub-County, County, Regional, or Super Admins."""
    ISSUE_CHOICES = [
        ('DAMAGED_GOODS', 'Damaged / Spoiled Produce on Arrival'),
        ('WRONG_QUANTITY', 'Short Weight / Missing Units'),
        ('QUALITY_MISMATCH', 'Produce Grade Does Not Match Listing'),
        ('DELIVERY_DELAY', 'Transporter Late / No-Show'),
        ('PAYMENT_ESCROW', 'Escrow / OTP Dispute'),
    ]

    STATUS_CHOICES = [
        ('OPEN', 'Open (Sub-County / County Review)'),
        ('ESCALATED_REGIONAL', 'Escalated to Regional Admin'),
        ('ESCALATED_SUPER', 'Escalated to Super Admin'),
        ('RESOLVED_REFUND_BUYER', 'Resolved - Refunded to Buyer'),
        ('RESOLVED_RELEASE_SELLER', 'Resolved - Released to Farmer/Transporter'),
        ('DISMISSED', 'Dismissed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket_number = models.CharField(max_length=20, unique=True, blank=True)
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='disputes'
    )
    raised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='raised_disputes'
    )
    issue_type = models.CharField(max_length=25, choices=ISSUE_CHOICES)
    description = models.TextField()
    evidence_photo = models.ImageField(upload_to='dispute_evidence/', blank=True, null=True)

    # Geographic Scoping (Filters which Sub-County, County, or Regional Admin sees this ticket)
    county = models.ForeignKey('locations.County', on_delete=models.PROTECT, related_name='disputes')
    sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.PROTECT, related_name='disputes')

    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='OPEN')
    assigned_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='assigned_disputes',
        blank=True,
        null=True
    )
    resolution_notes = models.TextField(blank=True, null=True)
    resolved_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            self.ticket_number = f"DSP-{uuid.uuid4().hex[:8].upper()}"
        if self.status.startswith('RESOLVED') and not self.resolved_at:
            self.resolved_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_number} - {self.order.order_number} ({self.status})"


class AdminAuditLog(models.Model):
    """Immutable log of all actions taken by Super, Regional, County, and Sub-County Admins."""
    ACTION_CHOICES = [
        ('APPROVE_ADMIN', 'Approved Admin Role Application'),
        ('REJECT_ADMIN', 'Rejected Admin Role Application'),
        ('APPROVE_KYC', 'Approved User KYC/KYB (Granted Blue Tick)'),
        ('REJECT_KYC', 'Rejected User KYC/KYB'),
        ('RESOLVE_DISPUTE', 'Resolved Order Dispute'),
        ('RELEASE_ESCROW', 'Manually Released / Refunded Escrow'),
        ('SUSPEND_USER', 'Suspended User Account'),
        ('UPDATE_MARKET_PRICE', 'Updated Regional Market Price Index'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='audit_logs'
    )
    action_type = models.CharField(max_length=30, choices=ACTION_CHOICES)
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='admin_actions_received',
        blank=True,
        null=True
    )
    target_reference = models.CharField(
        max_length=150,
        blank=True,
        null=True,
        help_text="Order number, Ticket number, or Listing ID affected"
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.admin_user.role}] {self.admin_user.full_name} - {self.action_type}"


class RegionalBroadcast(models.Model):
    """Allows Super, Regional, County, or Sub-County Admins to publish alerts/advisories to their jurisdiction."""
    TARGET_SCOPE_CHOICES = [
        ('NATIONAL', 'Platform-Wide (Super Admin)'),
        ('REGIONAL', 'Region-Wide'),
        ('COUNTY', 'County-Wide'),
        ('SUBCOUNTY', 'Sub-County Only'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='broadcasts'
    )
    scope = models.CharField(max_length=15, choices=TARGET_SCOPE_CHOICES, default='COUNTY')
    target_region = models.CharField(max_length=100, blank=True, null=True)
    target_county = models.ForeignKey('locations.County', on_delete=models.CASCADE, blank=True, null=True)
    target_sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.CASCADE, blank=True, null=True)

    title = models.CharField(max_length=200)
    message = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.scope}] {self.title}"
