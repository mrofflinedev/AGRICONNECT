from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import (
    User,
    KYCVerification,
    FarmerProfile,
    BuyerProfile,
    TransporterProfile,
    Follow,
)


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Returns JWT tokens alongside role, Blue Tick status, and profile completion state."""
    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = {
            'id': str(self.user.id),
            'full_name': self.user.full_name,
            'email': self.user.email,
            'phone_number': self.user.phone_number,
            'role': self.user.role,
            'kyc_status': self.user.kyc_status,
            'has_blue_tick': self.user.has_blue_tick,
            'is_profile_completed': self.user.is_profile_completed,
            'profile_picture': self.user.profile_picture.url if self.user.profile_picture else None,
        }
        return data


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = [
            'id', 'full_name', 'email', 'phone_number', 'password',
            'role', 'profile_picture', 'region', 'county', 'sub_county'
        ]
        read_only_fields = ['id']

    def validate_role(self, value):
        # Prevent users from self-assigning admin roles without Super Admin approval
        if value in ['SUBCOUNTY_ADMIN', 'COUNTY_ADMIN', 'REGIONAL_ADMIN', 'SUPER_ADMIN']:
            raise serializers.ValidationError(
                "Register as a standard user first, then submit an Admin KYC application."
            )
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user


class FarmerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = FarmerProfile
        fields = ['farm_name', 'primary_crops', 'farm_location', 'farm_size', 'credit_score']
        read_only_fields = ['credit_score']


class BuyerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerProfile
        fields = ['business_name', 'business_type', 'business_location', 'business_size']


class TransporterProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransporterProfile
        fields = [
            'company_name', 'operating_counties', 'vehicle_type',
            'vehicle_plate', 'vehicle_capacity', 'license_number'
        ]


class UserDetailSerializer(serializers.ModelSerializer):
    has_blue_tick = serializers.BooleanField(read_only=True)
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    farmer_profile = FarmerProfileSerializer(read_only=True)
    buyer_profile = BuyerProfileSerializer(read_only=True)
    transporter_profile = TransporterProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'full_name', 'email', 'phone_number', 'role',
            'profile_picture', 'bio', 'kyc_status', 'has_blue_tick',
            'is_profile_completed', 'region', 'county', 'sub_county',
            'followers_count', 'following_count', 'is_following',
            'farmer_profile', 'buyer_profile', 'transporter_profile',
            'date_joined'
        ]
        read_only_fields = ['id', 'email', 'role', 'kyc_status', 'has_blue_tick', 'date_joined']

    def get_followers_count(self, obj):
        return obj.followers.count()

    def get_following_count(self, obj):
        return obj.following.count()

    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Follow.objects.filter(follower=request.user, following=obj).exists()
        return False


class KYCVerificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = KYCVerification
        fields = [
            'id', 'verification_type', 'national_id_or_passport',
            'id_front_image', 'id_back_image', 'selfie_with_id',
            'business_reg_number', 'kra_pin', 'supporting_document',
            'applied_admin_role', 'target_region', 'target_county',
            'target_sub_county', 'status', 'rejection_reason', 'submitted_at'
        ]
        read_only_fields = ['id', 'status', 'rejection_reason', 'submitted_at']
