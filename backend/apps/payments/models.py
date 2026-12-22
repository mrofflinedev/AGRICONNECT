import uuid
import random
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator


class MpesaTransaction(models.Model):
    TRANSACTION_TYPE_CHOICES = [
        ('STK_PUSH', 'Customer STK Push (Escrow Deposit)'),
        ('B2C_FARMER', 'B2C Farmer Produce Payout'),
        ('B2C_TRANSPORTER', 'B2C Transporter Delivery Payout'),
        ('BNPL_REPAYMENT', 'Farm Credit / BNPL Auto-Deduction'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction_id = models.CharField(max_length=100, unique=True, blank=True)
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='mpesa_transactions'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mpesa_transactions'
    )
    transaction_type = models.CharField(
        max_length=25,
        choices=TRANSACTION_TYPE_CHOICES,
        default='STK_PUSH'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    phone_number = models.CharField(max_length=15)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')

    # M-Pesa Daraja Tracking Fields
    merchant_request_id = models.CharField(max_length=100, blank=True, null=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, null=True)
    mpesa_receipt_number = models.CharField(max_length=100, unique=True, blank=True, null=True)
    raw_callback_payload = models.JSONField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.transaction_id} - {self.status} (KES {self.amount})"


class EscrowLedger(models.Model):
    ESCROW_STATUS_CHOICES = [
        ('AWAITING_PAYMENT', 'Awaiting Buyer Payment'),
        ('HELD', 'Funds Held in Escrow'),
        ('RELEASED', 'Split Payout Released'),
        ('DISPUTED', 'Frozen Under Dispute'),
        ('REFUNDED', 'Refunded to Buyer'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='escrow_ledger'
    )
    deposit_transaction = models.OneToOneField(
        MpesaTransaction,
        on_delete=models.SET_NULL,
        related_name='escrow_ledger',
        blank=True,
        null=True
    )

    # 3-Way Split Breakdown
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    net_farmer_payout = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=Decimal('0.00')
    )
    transporter_payout = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=Decimal('0.00')
    )
    platform_commission = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=Decimal('0.00')
    )

    # 4-Digit Delivery Verification OTP
    delivery_otp = models.CharField(max_length=6, blank=True)
    otp_verified = models.BooleanField(default=False)

    status = models.CharField(
        max_length=25,
        choices=ESCROW_STATUS_CHOICES,
        default='AWAITING_PAYMENT'
    )
    is_released = models.BooleanField(default=False)
    released_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.delivery_otp:
            self.delivery_otp = f"{random.randint(1000, 9999)}"
        super().save(*args, **kwargs)

    def verify_otp_and_release(self, submitted_otp):
        """Verifies buyer's 4-digit OTP at drop-off and marks escrow ready for 3-way M-Pesa split."""
        if self.status != 'HELD':
            return False, "Escrow is not currently in HELD status."
        if str(submitted_otp).strip() != self.delivery_otp:
            return False, "Invalid 4-digit delivery OTP code."

        self.otp_verified = True
        self.is_released = True
        self.status = 'RELEASED'
        self.released_at = timezone.now()
        self.save()
        return True, "OTP verified. Split payouts released to farmer and transporter."

    def __str__(self):
        return f"Escrow Order #{self.order.id} - {self.status}"


class FarmCreditLoan(models.Model):
    """Digital Farm Credit & Agro-Input BNPL (repaid automatically from future harvest escrow payouts)."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending Approval'),
        ('ACTIVE', 'Active / Disbursed'),
        ('REPAID', 'Fully Repaid'),
        ('DEFAULTED', 'Overdue'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='credit_loans'
    )
    input_order = models.OneToOneField(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='bnpl_loan'
    )
    principal_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    amount_repaid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def balance_remaining(self):
        return self.principal_amount - self.amount_repaid

    def __str__(self):
        return f"BNPL Loan {self.farmer.full_name} - Balance: KES {self.balance_remaining}"
