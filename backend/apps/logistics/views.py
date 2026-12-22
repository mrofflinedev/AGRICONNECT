from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend

from .models import GroupageTrip, DeliveryJob, TransportBid, TrackingMilestone
from .serializers import GroupageTripSerializer, DeliveryJobSerializer, TransportBidSerializer, TrackingMilestoneSerializer

class GroupageTripListCreateView(generics.ListCreateAPIView):
    queryset = GroupageTrip.objects.filter(status='OPEN').select_related('transporter', 'origin_sub_county', 'destination_county')
    serializer_class = GroupageTripSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['origin_county', 'origin_sub_county', 'destination_county', 'is_return_load']

    def perform_create(self, serializer):
        if self.request.user.role != 'TRANSPORTER':
            raise permissions.PermissionDenied("Only verified transporters can publish groupage trips.")
        serializer.save(transporter=self.request.user)

class DeliveryJobListCreateView(generics.ListCreateAPIView):
    queryset = DeliveryJob.objects.all().select_related('order', 'transporter').prefetch_related('bids', 'tracking_milestones')
    serializer_class = DeliveryJobSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'pickup_county', 'dropoff_county']

class SubmitTransportBidView(generics.CreateAPIView):
    serializer_class = TransportBidSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        if self.request.user.role != 'TRANSPORTER':
            raise permissions.PermissionDenied("Only transporters can bid on delivery jobs.")
        serializer.save(transporter=self.request.user)

class AcceptTransportBidView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, bid_id):
        bid = get_object_or_404(TransportBid, id=bid_id)
        job = bid.delivery_job
        if request.user not in [job.order.buyer, job.order.farmer]:
            return Response({"detail": "Unauthorized."}, status=status.HTTP_403_FORBIDDEN)

        bid.status = 'ACCEPTED'
        bid.save()
        job.bids.exclude(id=bid.id).update(status='REJECTED')

        job.transporter = bid.transporter
        job.agreed_transport_fee = bid.bid_amount
        job.status = 'ASSIGNED'
        job.save()

        # Sync transport fee onto EscrowLedger
        escrow = job.order.escrow_ledger
        escrow.transporter_payout = bid.bid_amount
        escrow.save(update_fields=['transporter_payout'])

        return Response(DeliveryJobSerializer(job).data)

class UpdateDeliveryMilestoneView(APIView):
    """Logs transit milestones and uploads proof-of-delivery photo."""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, job_id):
        job = get_object_or_404(DeliveryJob, id=job_id, transporter=request.user)
        new_status = request.data.get('status')
        if new_status:
            job.status = new_status
        if 'proof_of_delivery_photo' in request.FILES:
            job.proof_of_delivery_photo = request.FILES['proof_of_delivery_photo']
        job.save()

        TrackingMilestone.objects.create(
            delivery_job=job,
            milestone_type=request.data.get('milestone_type', job.status),
            location_name=request.data.get('location_name', ''),
            description=request.data.get('description', '')
        )
        return Response(DeliveryJobSerializer(job).data)
