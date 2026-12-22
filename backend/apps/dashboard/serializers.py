from rest_framework import serializers
from apps.users.models import KYCVerification, User
from .models import DisputeTicket, AdminAuditLog, RegionalBroadcast


class AdminKYCReviewListSerializer(serializers.ModelSerializer):
    """Displays pending KYC/KYB and Admin role applications with applicant details."""
    applicant_id = serializers.UUIDField(source='user.id', read_only=True)
    applicant_name = serializers.CharField(source='user.full_name', read_only=True)
    applicant_email = serializers.EmailField(source='user.email', read_only=True)
    applicant_phone = serializers.CharField(source='user.phone_number', read_only=True)
    applicant_role = serializers.CharField(source='user.role', read_only=True)
    profile_picture = serializers.ImageField(source='user.profile_picture', read_only=True)
    target_county_name = serializers.CharField(source='target_county.name', read_only=True, default=None)
    target_sub_county_name = serializers.CharField(source='target_sub_county.name', read_only=True, default=None)

    class Meta:
        model = KYCVerification
        fields = [
            'id', 'applicant_id', 'applicant_name', 'applicant_email',
            'applicant_phone', 'applicant_role', 'profile_picture',
            'verification_type', 'national_id_or_passport',
            'id_front_image', 'id_back_image', 'selfie_with_id',
            'business_reg_number', 'kra_pin', 'supporting_document',
            'applied_admin_role', 'target_region', 'target_county',
            'target_county_name', 'target_sub_county', 'target_sub_county_name',
            'status', 'rejection_reason', 'submitted_at', 'reviewed_at'
        ]


class KYCDecisionSerializer(serializers.Serializer):
    """Validates Approve/Reject decisions by an authorized admin."""
    decision = serializers.ChoiceField(choices=['APPROVED', 'REJECTED'])
    rejection_reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs['decision'] == 'REJECTED' and not attrs.get('rejection_reason'):
            raise serializers.ValidationError(
                {"rejection_reason": "Provide a clear reason when rejecting a KYC/KYB or Admin application."}
            )
        return attrs


class DisputeTicketSerializer(serializers.ModelSerializer):
    raised_by_name = serializers.CharField(source='raised_by.full_name', read_only=True)
    order_number = serializers.CharField(source='order.order_number', read_only=True)
    county_name = serializers.CharField(source='county.name', read_only=True)
    sub_county_name = serializers.CharField(source='sub_county.name', read_only=True)

    class Meta:
        model = DisputeTicket
        fields = [
            'id', 'ticket_number', 'order', 'order_number',
            'raised_by', 'raised_by_name', 'issue_type', 'description',
            'evidence_photo', 'county', 'county_name', 'sub_county',
            'sub_county_name', 'status', 'assigned_admin',
            'resolution_notes', 'resolved_at', 'created_at'
        ]
        read_only_fields = ['id', 'ticket_number', 'raised_by', 'resolved_at', 'created_at']


class AdminAuditLogSerializer(serializers.ModelSerializer):
    admin_name = serializers.CharField(source='admin_user.full_name', read_only=True)
    admin_role = serializers.CharField(source='admin_user.role', read_only=True)
    target_user_name = serializers.CharField(source='target_user.full_name', read_only=True, default=None)

    class Meta:
        model = AdminAuditLog
        fields = [
            'id', 'admin_name', 'admin_role', 'action_type',
            'target_user_name', 'target_reference', 'notes', 'created_at'
        ]


class RegionalBroadcastSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.full_name', read_only=True)
    author_role = serializers.CharField(source='author.role', read_only=True)

    class Meta:
        model = RegionalBroadcast
        fields = [
            'id', 'author', 'author_name', 'author_role', 'scope',
            'target_region', 'target_county', 'target_sub_county',
            'title', 'message', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'author', 'created_at']
