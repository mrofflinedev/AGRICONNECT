from django.db.models import Sum, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status, permissions, serializers
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.users.models import User, KYCVerification
from apps.orders.models import Order
from apps.marketplace.models import ProductListing
from .models import DisputeTicket, AdminAuditLog, RegionalBroadcast
from .serializers import (
    AdminKYCReviewListSerializer,
    KYCDecisionSerializer,
    DisputeTicketSerializer,
    AdminAuditLogSerializer,
    RegionalBroadcastSerializer,
)

ADMIN_ROLES = ['SUBCOUNTY_ADMIN', 'COUNTY_ADMIN', 'REGIONAL_ADMIN', 'SUPER_ADMIN']

class IsVerifiedAdmin(permissions.BasePermission):
    """Allows access only to approved Super, Regional, County, or Sub-County Admins."""
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role in ADMIN_ROLES
            and user.kyc_status == 'APPROVED'
        )

def scope_queryset_by_admin(queryset, admin_user, county_field='county', sub_county_field='sub_county', region_field='county__region'):
    """Filters any queryset strictly to the logged-in admin's geographic jurisdiction."""
    if admin_user.role == 'SUPER_ADMIN':
        return queryset
    if admin_user.role == 'REGIONAL_ADMIN' and admin_user.region:
        return queryset.filter(**{region_field: admin_user.region})
    if admin_user.role == 'COUNTY_ADMIN' and admin_user.county:
        return queryset.filter(**{county_field: admin_user.county})
    if admin_user.role == 'SUBCOUNTY_ADMIN' and admin_user.sub_county:
        return queryset.filter(**{sub_county_field: admin_user.sub_county})
    return queryset.none()

class AdminDashboardOverviewView(APIView):
    permission_classes = [IsVerifiedAdmin]

    def get(self, request):
        admin = request.user

        users_qs = scope_queryset_by_admin(
            User.objects.exclude(role__in=ADMIN_ROLES),
            admin,
            county_field='county',
            sub_county_field='sub_county',
            region_field='region'
        )
        orders_qs = scope_queryset_by_admin(
            Order.objects.all(),
            admin,
            county_field='delivery_county',
            sub_county_field='delivery_sub_county',
            region_field='delivery_county__region'
        )
        listings_qs = scope_queryset_by_admin(
            ProductListing.objects.filter(is_active=True),
            admin
        )
        disputes_qs = scope_queryset_by_admin(
            DisputeTicket.objects.filter(status__in=['OPEN', 'ESCALATED_REGIONAL', 'ESCALATED_SUPER']),
            admin
        )
        kyc_qs = scope_queryset_by_admin(
            KYCVerification.objects.filter(status='PENDING', applied_admin_role='NONE'),
            admin,
            county_field='user__county',
            sub_county_field='user__sub_county',
            region_field='user__region'
        )

        gmv = orders_qs.filter(
            status__in=['PAID_ESCROW', 'IN_TRANSIT', 'DELIVERED', 'COMPLETED']
        ).aggregate(total=Sum('total_price'))['total'] or 0

        data = {
            'admin_profile': {
                'full_name': admin.full_name,
                'role': admin.role,
                'has_blue_tick': admin.has_blue_tick,
                'jurisdiction': {
                    'region': admin.region,
                    'county': admin.county.name if admin.county else None,
                    'sub_county': admin.sub_county.name if admin.sub_county else None,
                }
            },
            'metrics': {
                'total_users': users_qs.count(),
                'verified_blue_tick_users': users_qs.filter(kyc_status='APPROVED').count(),
                'farmers_count': users_qs.filter(role='FARMER').count(),
                'buyers_count': users_qs.filter(role='BUYER').count(),
                'transporters_count': users_qs.filter(role='TRANSPORTER').count(),
                'active_listings': listings_qs.count(),
                'total_orders': orders_qs.count(),
                'gross_merchandise_value': gmv,
                'pending_kyc_kyb_reviews': kyc_qs.count(),
                'open_disputes': disputes_qs.count(),
            }
        }

        if admin.role == 'SUPER_ADMIN':
            pending_admin_apps = KYCVerification.objects.filter(
                status='PENDING'
            ).exclude(applied_admin_role='NONE').count()
            data['metrics']['pending_admin_role_applications'] = pending_admin_apps

        return Response(data)

class PendingKYCQueueView(generics.ListAPIView):
    serializer_class = AdminKYCReviewListSerializer
    permission_classes = [IsVerifiedAdmin]

    def get_queryset(self):
        admin = self.request.user
        review_type = self.request.query_params.get('type', 'users')

        if review_type == 'admin_applications':
            if admin.role != 'SUPER_ADMIN':
                return KYCVerification.objects.none()
            return KYCVerification.objects.filter(
                status='PENDING'
            ).exclude(applied_admin_role='NONE').order_by('submitted_at')

        base_qs = KYCVerification.objects.filter(status='PENDING', applied_admin_role='NONE')
        return scope_queryset_by_admin(
            base_qs,
            admin,
            county_field='user__county',
            sub_county_field='user__sub_county',
            region_field='user__region'
        ).order_by('submitted_at')

class ReviewKYCApplicationView(APIView):
    permission_classes = [IsVerifiedAdmin]

    def post(self, request, kyc_id):
        admin = request.user
        kyc = get_object_or_404(KYCVerification, id=kyc_id)

        if kyc.applied_admin_role != 'NONE' and admin.role != 'SUPER_ADMIN':
            return Response(
                {"detail": "Only the Super Admin can approve or reject Regional, County, or Sub-County Admin applications."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = KYCDecisionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        decision = serializer.validated_data['decision']
        reason = serializer.validated_data.get('rejection_reason', '')

        kyc.status = decision
        kyc.rejection_reason = reason if decision == 'REJECTED' else ''
        kyc.reviewed_by = admin
        kyc.reviewed_at = timezone.now()
        kyc.save()

        if kyc.applied_admin_role != 'NONE':
            action = 'APPROVE_ADMIN' if decision == 'APPROVED' else 'REJECT_ADMIN'
        else:
            action = 'APPROVE_KYC' if decision == 'APPROVED' else 'REJECT_KYC'

        AdminAuditLog.objects.create(
            admin_user=admin,
            action_type=action,
            target_user=kyc.user,
            target_reference=str(kyc.id),
            notes=reason or f"{decision} by {admin.full_name}"
        )

        return Response(
            {
                "message": f"Application {decision.lower()} successfully.",
                "user_has_blue_tick": kyc.user.has_blue_tick,
                "user_role": kyc.user.role
            },
            status=status.HTTP_200_OK
        )

class DisputeTicketListCreateView(generics.ListCreateAPIView):
    serializer_class = DisputeTicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in ADMIN_ROLES and user.kyc_status == 'APPROVED':
            return scope_queryset_by_admin(DisputeTicket.objects.all(), user)
        return DisputeTicket.objects.filter(raised_by=user)

    def perform_create(self, serializer):
        serializer.save(raised_by=self.request.user)

class ResolveOrEscalateDisputeView(APIView):
    permission_classes = [IsVerifiedAdmin]

    def post(self, request, ticket_id):
        admin = request.user
        ticket = get_object_or_404(DisputeTicket, id=ticket_id)
        new_status = request.data.get('status')
        resolution_notes = request.data.get('resolution_notes', '')

        valid_statuses = [choice[0] for choice in DisputeTicket.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response({"detail": "Invalid dispute status."}, status=status.HTTP_400_BAD_REQUEST)

        ticket.status = new_status
        ticket.assigned_admin = admin
        ticket.resolution_notes = resolution_notes
        ticket.save()

        AdminAuditLog.objects.create(
            admin_user=admin,
            action_type='RESOLVE_DISPUTE',
            target_user=ticket.raised_by,
            target_reference=ticket.ticket_number,
            notes=f"Status set to {new_status}: {resolution_notes}"
        )

        return Response(DisputeTicketSerializer(ticket).data)

class RegionalBroadcastListCreateView(generics.ListCreateAPIView):
    serializer_class = RegionalBroadcastSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role in ADMIN_ROLES:
            return RegionalBroadcast.objects.all()
        return RegionalBroadcast.objects.filter(
            Q(scope='NATIONAL')
            | Q(scope='REGIONAL', target_region=user.region)
            | Q(scope='COUNTY', target_county=user.county)
            | Q(scope='SUBCOUNTY', target_sub_county=user.sub_county),
            is_active=True
        )

    def perform_create(self, serializer):
        if self.request.user.role not in ADMIN_ROLES or self.request.user.kyc_status != 'APPROVED':
            raise permissions.PermissionDenied("Only verified admins can publish broadcasts.")
        serializer.save(author=self.request.user)

class AdminAuditLogListView(generics.ListAPIView):
    serializer_class = AdminAuditLogSerializer
    permission_classes = [IsVerifiedAdmin]

    def get_queryset(self):
        if self.request.user.role == 'SUPER_ADMIN':
            return AdminAuditLog.objects.all()
        return AdminAuditLog.objects.filter(admin_user=self.request.user)

# =========================
# ALL MEMBERS MANAGEMENT
# =========================

class AdminMemberSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    full_name = serializers.CharField(read_only=True)
    email = serializers.EmailField(read_only=True)
    phone = serializers.CharField(read_only=True, allow_null=True)
    role = serializers.CharField(read_only=True)
    kyc_status = serializers.CharField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    county = serializers.SerializerMethodField()
    county_name = serializers.SerializerMethodField()
    sub_county = serializers.SerializerMethodField()
    date_joined = serializers.DateTimeField(read_only=True)

    def get_county(self, obj):
        return obj.county.name if getattr(obj, 'county', None) else None

    def get_county_name(self, obj):
        return obj.county.name if getattr(obj, 'county', None) else None

    def get_sub_county(self, obj):
        return obj.sub_county.name if getattr(obj, 'sub_county', None) else None

class AdminMembersListView(generics.ListAPIView):
    """GET /dashboard/members/ — all members in admin's jurisdiction."""
    serializer_class = AdminMemberSerializer
    permission_classes = [IsVerifiedAdmin]

    def get_queryset(self):
        admin = self.request.user
        qs = User.objects.all().order_by('-date_joined')
        if admin.role == 'SUPER_ADMIN':
            return qs.exclude(role='SUPER_ADMIN')
        return scope_queryset_by_admin(
            qs.exclude(role__in=ADMIN_ROLES),
            admin,
            county_field='county',
            sub_county_field='sub_county',
            region_field='region'
        )

class AdminMemberSuspendView(APIView):
    """POST /dashboard/members/<id>/suspend/ — body: { is_active: true/false, reason: '' }"""
    permission_classes = [IsVerifiedAdmin]

    def post(self, request, member_id):
        admin = request.user
        member = get_object_or_404(User, id=member_id)

        if member.id == admin.id:
            return Response({"detail": "You cannot suspend yourself."}, status=status.HTTP_400_BAD_REQUEST)
        if member.role in ADMIN_ROLES and admin.role != 'SUPER_ADMIN':
            return Response({"detail": "Only Super Admin can suspend other admins."}, status=status.HTTP_403_FORBIDDEN)
        if member.role == 'SUPER_ADMIN':
            return Response({"detail": "Cannot suspend a Super Admin."}, status=status.HTTP_403_FORBIDDEN)

        is_active = request.data.get('is_active')
        reason = request.data.get('reason', '')
        if is_active is None:
            return Response({"detail": "is_active is required."}, status=status.HTTP_400_BAD_REQUEST)

        member.is_active = bool(is_active)
        member.save(update_fields=['is_active'])

        AdminAuditLog.objects.create(
            admin_user=admin,
            action_type='UNSUSPEND_USER' if is_active else 'SUSPEND_USER',
            target_user=member,
            target_reference=member.email,
            notes=reason or f"{'Unsuspended' if is_active else 'Suspended'} by {admin.full_name}"
        )
        return Response({
            "message": f"{member.email} {'unsuspended' if is_active else 'suspended'}.",
            "is_active": member.is_active,
        })

class AdminMemberDeleteView(APIView):
    """DELETE /dashboard/members/<id>/ — permanently remove member."""
    permission_classes = [IsVerifiedAdmin]

    def delete(self, request, member_id):
        admin = request.user
        member = get_object_or_404(User, id=member_id)

        if member.id == admin.id:
            return Response({"detail": "You cannot remove yourself."}, status=status.HTTP_400_BAD_REQUEST)
        if member.role in ADMIN_ROLES:
            return Response({"detail": "Cannot remove an admin from here. Use Django Admin."}, status=status.HTTP_403_FORBIDDEN)

        email = member.email
        member.delete()

        AdminAuditLog.objects.create(
            admin_user=admin,
            action_type='DELETE_USER',
            target_user=None,
            target_reference=email,
            notes=f"Removed {email} by {admin.full_name}"
        )
        return Response({"message": f"{email} removed."}, status=status.HTTP_200_OK)