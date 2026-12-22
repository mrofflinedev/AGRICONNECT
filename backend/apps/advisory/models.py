import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.marketplace.models import ProductListing


class MarketPriceBenchmark(models.Model):
    """County-by-county commodity price index powering the Regional Price Heatmap & Arbitrage Alerts."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        'marketplace.Category',
        on_delete=models.CASCADE,
        related_name='price_benchmarks'
    )
    commodity_name = models.CharField(max_length=120, help_text="e.g., Dry White Maize, Roma Tomatoes, Tilapia")
    county = models.ForeignKey(
        'locations.County',
        on_delete=models.CASCADE,
        related_name='market_price_benchmarks'
    )
    market_center = models.ForeignKey(
        'locations.MarketCenter',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='price_benchmarks'
    )
    average_price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    unit = models.CharField(max_length=20, choices=ProductListing.UNIT_CHOICES, default='kg')
    effective_date = models.DateField(default=timezone.localdate)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='recorded_benchmarks'
    )

    class Meta:
        unique_together = ('commodity_name', 'county', 'market_center', 'effective_date')
        ordering = ['-effective_date', 'county__name']

    def __str__(self):
        return f"{self.commodity_name} - {self.county.name}: KES {self.average_price_per_unit}/{self.unit} ({self.effective_date})"


class CropDiseaseScan(models.Model):
    """AI Crop Disease & Pest Scanner storing leaf photos, diagnoses, treatments, and recommended agro-inputs."""
    SEVERITY_CHOICES = [
        ('HEALTHY', 'Healthy Crop'),
        ('LOW', 'Mild / Early Stage'),
        ('MODERATE', 'Moderate Infection'),
        ('SEVERE', 'Severe / Urgent Action Needed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='disease_scans'
    )
    crop_name = models.CharField(max_length=100, help_text="e.g., Maize, Tomato, Kale (Sukuma Wiki)")
    leaf_image = models.ImageField(upload_to='disease_scans/')
    detected_condition = models.CharField(max_length=150, blank=True, null=True)
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    severity = models.CharField(max_length=15, choices=SEVERITY_CHOICES, default='MODERATE')
    diagnosis_summary = models.TextField(blank=True, null=True)
    organic_treatment = models.TextField(blank=True, null=True)
    chemical_treatment = models.TextField(blank=True, null=True)
    recommended_input_category = models.ForeignKey(
        'marketplace.Category',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        help_text="Links farmers directly to verified agrovets selling the cure"
    )
    scanned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-scanned_at']

    def __str__(self):
        return f"Scan: {self.crop_name} -> {self.detected_condition or 'Pending'} ({self.farmer.full_name})"


class SeasonalCropCalendar(models.Model):
    """Interactive planting & peak harvest calendar per county so buyers plan bulk sourcing ahead of price spikes."""
    SEASON_STATUS_CHOICES = [
        ('PLANTING', 'Planting Window'),
        ('GROWING', 'Growing / Pre-Harvest'),
        ('PEAK_HARVEST', 'Peak Harvest (Abundant Supply)'),
        ('OFF_SEASON', 'Off-Season (Low Supply)'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    crop_name = models.CharField(max_length=100)
    category = models.ForeignKey('marketplace.Category', on_delete=models.CASCADE, related_name='seasonal_calendars')
    county = models.ForeignKey('locations.County', on_delete=models.CASCADE, related_name='seasonal_calendars')
    start_month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    end_month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    phase = models.CharField(max_length=20, choices=SEASON_STATUS_CHOICES, default='PEAK_HARVEST')
    notes = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['start_month', 'crop_name']

    def __str__(self):
        return f"{self.crop_name} in {self.county.name}: {self.get_phase_display()} (Months {self.start_month}-{self.end_month})"


class AdvisoryPost(models.Model):
    """Agronomy tips, weather alerts, and market trend guides in English or Kiswahili."""
    LANGUAGE_CHOICES = [
        ('EN', 'English'),
        ('SW', 'Kiswahili'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    content = models.TextField()
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default='EN')
    cover_image = models.ImageField(upload_to='advisory_posts/', blank=True, null=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='advisory_posts'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.language}] {self.title}"


class PostComment(models.Model):
    """Farmer & buyer comments on advisory posts."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey(
        AdvisoryPost,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    commenter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='post_comments'
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        author_name = self.commenter.full_name if self.commenter else "Deleted User"
        return f"Comment by {author_name} on {self.post.title}"
