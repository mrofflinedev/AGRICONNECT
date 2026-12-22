import uuid
from io import BytesIO
import qrcode
from django.core.files import File
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        related_name='subcategories',
        blank=True,
        null=True
    )
    description = models.TextField(blank=True, null=True)
    icon = models.ImageField(upload_to='category_icons/', blank=True, null=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def __str__(self):
        return self.name


class ProductListing(models.Model):
    LISTING_TYPE_CHOICES = [
        ('PRODUCE', 'Farm Produce'),
        ('INPUT', 'Agro-Input (Seeds / Fertilizer / Feed)'),
        ('EQUIPMENT', 'Equipment Rental (Tractor / Sheller / Pump / Dryer)'),
        ('SURPLUS_FLASH', 'Zero-Waste Surplus / Seconds Flash Deal'),
    ]

    UNIT_CHOICES = [
        ('kg', 'Kilogram (kg)'),
        ('g', 'Gram (g)'),
        ('sack_90kg', '90kg Sack'),
        ('crate', 'Crate'),
        ('bunch', 'Bunch'),
        ('l', 'Litre (L)'),
        ('ml', 'Millilitre (ml)'),
        ('piece', 'Piece / Unit'),
        ('hour', 'Per Hour (Rental)'),
        ('acre', 'Per Acre (Rental)'),
    ]

    GRADE_CHOICES = [
        ('GRADE_1', 'Grade 1 (Premium)'),
        ('GRADE_2', 'Grade 2 (Standard)'),
        ('SECONDS', 'Seconds / Processing Grade'),
    ]

    HARVEST_STATUS_CHOICES = [
        ('HARVESTED', 'Harvested & Ready'),
        ('NOT_HARVESTED', 'Pre-Harvest (Forward Contract)'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listings'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='listings'
    )
    listing_type = models.CharField(
        max_length=20,
        choices=LISTING_TYPE_CHOICES,
        default='PRODUCE'
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)
    voice_note = models.FileField(
        upload_to='listing_voice_notes/',
        blank=True,
        null=True,
        help_text="Audio description in English or Kiswahili"
    )

    # Pricing & Stock
    price_per_unit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(1)]
    )
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default='kg')
    available_units = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    minimum_order_quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )

    # Quality Passport & Traceability
    quality_grade = models.CharField(
        max_length=15,
        choices=GRADE_CHOICES,
        default='GRADE_1'
    )
    is_organic = models.BooleanField(default=False)
    harvest_status = models.CharField(
        max_length=20,
        choices=HARVEST_STATUS_CHOICES,
        default='HARVESTED'
    )
    harvest_date = models.DateField(blank=True, null=True)
    inputs_used = models.TextField(
        blank=True,
        null=True,
        help_text="Fertilizers, seeds, or treatments used for batch traceability"
    )
    traceability_qr = models.ImageField(upload_to='qr_codes/', blank=True, null=True)

    # Cold-Chain & Perishability Countdown
    is_perishable = models.BooleanField(default=False)
    expires_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Freshness countdown deadline for perishable items"
    )

    # Location Filtering (Aligned with locations.MarketCenter)
    county = models.ForeignKey(
        'locations.County',
        on_delete=models.CASCADE,
        related_name='listings'
    )
    sub_county = models.ForeignKey(
        'locations.SubCounty',
        on_delete=models.CASCADE,
        related_name='listings'
    )
    market_center = models.ForeignKey(
        'locations.MarketCenter',
        on_delete=models.SET_NULL,
        related_name='listings',
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.traceability_qr:
            qr_data = (
                f"AgriConnect | Batch: {self.id} | "
                f"Item: {self.title} | Grade: {self.quality_grade}"
            )
            qr_img = qrcode.make(qr_data)
            buffer = BytesIO()
            qr_img.save(buffer, format='PNG')
            self.traceability_qr.save(f"qr_{self.id}.png", File(buffer), save=False)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False

    def __str__(self):
        return f"{self.title} - KES {self.price_per_unit}/{self.unit}"


class ListingImage(models.Model):
    listing = models.ForeignKey(
        ProductListing,
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to='listing_images/')
    is_primary = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.listing.title}"


class SavedListing(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_listings'
    )
    listing = models.ForeignKey(
        ProductListing,
        on_delete=models.CASCADE,
        related_name='saved_by'
    )
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'listing')

    def __str__(self):
        return f"{self.user} saved {self.listing.title}"
