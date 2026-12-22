import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    def create_user(self, email, phone_number, full_name, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must provide an email address")
        if not phone_number:
            raise ValueError("Users must provide a phone number")

        email = self.normalize_email(email)
        user = self.model(
            email=email,
            phone_number=phone_number,
            full_name=full_name,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, phone_number, full_name, password=None, **extra_fields):
        extra_fields.setdefault('role', 'SUPER_ADMIN')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('kyc_status', 'APPROVED')
        extra_fields.setdefault('is_profile_completed', True)

        return self.create_user(email, phone_number, full_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('FARMER', 'Farmer'),
        ('BUYER', 'Buyer'),
        ('TRANSPORTER', 'Transporter'),
        ('AGROVET', 'Agrovet / Equipment Owner'),
        ('SUBCOUNTY_ADMIN', 'Sub-County Admin'),
        ('COUNTY_ADMIN', 'County Admin'),
        ('REGIONAL_ADMIN', 'Regional Admin'),
        ('SUPER_ADMIN', 'Super Admin'),
    ]

    KYC_STATUS_CHOICES = [
        ('NOT_SUBMITTED', 'Not Submitted'),
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved (Verified Blue Tick)'),
        ('REJECTED', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, unique=True)
    role = models.CharField(max_length=25, choices=ROLE_CHOICES, default='FARMER')

    # Profile Picture & Post-KYC Profile Completion
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    is_profile_completed = models.BooleanField(
        default=False,
        help_text="Unlocked and completed after KYC/KYB verification"
    )

    # KYC / KYB & Verified Blue Tick
    kyc_status = models.CharField(max_length=20, choices=KYC_STATUS_CHOICES, default='NOT_SUBMITTED')

    # Geographic Assignment (Used for user filtering & Admin jurisdiction scoping)
    region = models.CharField(max_length=100, blank=True, null=True)
    county = models.ForeignKey('locations.County', on_delete=models.SET_NULL, blank=True, null=True)
    sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.SET_NULL, blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['phone_number', 'full_name']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    @property
    def has_blue_tick(self):
        """Returns True for all approved KYC/KYB users & approved admins."""
        return self.kyc_status == 'APPROVED'

    def __str__(self):
        return f"{self.full_name} ({self.role})"


class KYCVerification(models.Model):
    """Handles KYC (individuals/admins) and KYB (businesses/cooperatives) uploads."""
    VERIFICATION_TYPE_CHOICES = [
        ('KYC', 'Individual KYC (Farmer / Transporter / Admin Applicant)'),
        ('KYB', 'Business KYB (Hotel / Retailer / Cooperative / Agrovet)'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='kyc_record')
    verification_type = models.CharField(max_length=10, choices=VERIFICATION_TYPE_CHOICES, default='KYC')

    # Identity & Business Documents
    national_id_or_passport = models.CharField(max_length=50)
    id_front_image = models.ImageField(upload_to='kyc/ids/')
    id_back_image = models.ImageField(upload_to='kyc/ids/', blank=True, null=True)
    selfie_with_id = models.ImageField(upload_to='kyc/selfies/', blank=True, null=True)

    # KYB / Role-Specific Documents (Business Permit, KRA PIN, Logbook, Appointment Letter)
    business_reg_number = models.CharField(max_length=100, blank=True, null=True)
    kra_pin = models.CharField(max_length=30, blank=True, null=True)
    supporting_document = models.FileField(
        upload_to='kyc/documents/',
        blank=True,
        null=True,
        help_text="Business permit, vehicle logbook, or admin appointment credential"
    )

    # Admin Application Jurisdiction (For Regional, County, and Sub-County Admin applicants)
    applied_admin_role = models.CharField(
        max_length=25,
        choices=[
            ('NONE', 'Not Applying for Admin'),
            ('SUBCOUNTY_ADMIN', 'Sub-County Admin'),
            ('COUNTY_ADMIN', 'County Admin'),
            ('REGIONAL_ADMIN', 'Regional Admin'),
        ],
        default='NONE'
    )
    target_region = models.CharField(max_length=100, blank=True, null=True)
    target_county = models.ForeignKey('locations.County', on_delete=models.SET_NULL, blank=True, null=True)
    target_sub_county = models.ForeignKey('locations.SubCounty', on_delete=models.SET_NULL, blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    rejection_reason = models.TextField(blank=True, null=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_kycs'
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Sync approval/rejection directly onto the User account & Blue Tick status
        user = self.user
        if self.status == 'APPROVED':
            user.kyc_status = 'APPROVED'
            if self.applied_admin_role != 'NONE':
                user.role = self.applied_admin_role
                user.is_staff = True
                user.region = self.target_region or user.region
                user.county = self.target_county or user.county
                user.sub_county = self.target_sub_county or user.sub_county
            user.save()
        elif self.status == 'REJECTED':
            user.kyc_status = 'REJECTED'
            user.save()

    def __str__(self):
        return f"{self.verification_type} - {self.user.full_name} ({self.status})"


class FarmerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='farmer_profile')
    farm_name = models.CharField(max_length=255)
    primary_crops = models.JSONField(default=list, help_text="List of crops grown e.g. ['Maize', 'Tomatoes']")
    farm_location = models.CharField(max_length=255)
    farm_size = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Size of the farm in acres",
        validators=[MinValueValidator(0)]
    )
    credit_score = models.PositiveIntegerField(default=500, help_text="Internal score for Input BNPL")

    class Meta:
        verbose_name = 'Farmer Profile'
        verbose_name_plural = 'Farmer Profiles'

    def __str__(self):
        return f"{self.farm_name} ({self.user.full_name})"


class BuyerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='buyer_profile')
    business_name = models.CharField(max_length=255)
    business_type = models.CharField(max_length=100, help_text="e.g., Hotel, Supermarket, Retailer, Individual")
    business_location = models.CharField(max_length=255)
    business_size = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Size of the business in square feet",
        validators=[MinValueValidator(0)],
        default=0
    )

    class Meta:
        verbose_name = 'Buyer Profile'
        verbose_name_plural = 'Buyer Profiles'

    def __str__(self):
        return f"{self.business_name} ({self.user.full_name})"


class TransporterProfile(models.Model):
    VEHICLE_CHOICES = [
        ('TRUCK', 'Truck'),
        ('VAN', 'Van'),
        ('MOTORCYCLE', 'Motorcycle'),
        ('PICKUP', 'Pickup'),
        ('LORRY', 'Lorry'),
        ('REFRIGERATED', 'Refrigerated Truck'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transporter_profile')
    company_name = models.CharField(max_length=255, blank=True, null=True)
    operating_counties = models.ManyToManyField('locations.County', related_name='transporters', blank=True)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, default='PICKUP')
    vehicle_plate = models.CharField(max_length=20, unique=True)
    vehicle_capacity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Capacity of the vehicle in tons",
        validators=[MinValueValidator(0)]
    )
    license_number = models.CharField(max_length=100)

    class Meta:
        verbose_name = 'Transporter Profile'


class Follow(models.Model):
    follower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('follower', 'following')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.follower.full_name} follows {self.following.full_name}'
