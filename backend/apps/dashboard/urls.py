from django.urls import path
from .views import (
    AdminDashboardOverviewView,
    PendingKYCQueueView,
    ReviewKYCApplicationView,
    DisputeTicketListCreateView,
    ResolveOrEscalateDisputeView,
    RegionalBroadcastListCreateView,
    AdminAuditLogListView,
)

urlpatterns = [
    path('overview/', AdminDashboardOverviewView.as_view(), name='admin-dashboard-overview'),
    path('kyc-queue/', PendingKYCQueueView.as_view(), name='admin-kyc-queue'),
    path('kyc-review/<uuid:kyc_id>/', ReviewKYCApplicationView.as_view(), name='admin-kyc-review'),
    path('disputes/', DisputeTicketListCreateView.as_view(), name='admin-disputes'),
    path('disputes/<uuid:ticket_id>/action/', ResolveOrEscalateDisputeView.as_view(), name='admin-dispute-action'),
    path('broadcasts/', RegionalBroadcastListCreateView.as_view(), name='admin-broadcasts'),
    path('audit-logs/', AdminAuditLogListView.as_view(), name='admin-audit-logs'),
    ]