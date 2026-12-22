from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.marketplace.models import ProductListing
from apps.payments.models import EscrowLedger
from .models import PriceOffer, Order, GroupBuyPool, GroupBuyContribution
from .serializers import PriceOfferSerializer, OrderSerializer, GroupBuyPoolSerializer

class PriceOfferListCreateView(generics.ListCreateAPIView):
    """Idempotent bulk price offer creation & listing."""
    serializer_class = PriceOfferSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return PriceOffer.objects.filter(Q(buyer=user) | Q(product__seller=user))

    def create(self, request, *args, **kwargs):
        client_req_id = request.data.get('client_request_id')
        if client_req_id:
            existing = PriceOffer.objects.filter(client_request_id=client_req_id).first()
            if existing:
                return Response(PriceOfferSerializer(existing).data, status=status.HTTP_200_OK)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(buyer=self.request.user)

class RespondPriceOfferView(APIView):
    """Allows farmer to ACCEPT, REJECT, or COUNTER a buyer's price offer."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, offer_id):
        offer = get_object_or_404(PriceOffer, id=offer_id)
        if offer.product.seller != request.user:
            return Response({"detail": "Only the seller can respond to this offer."}, status=status.HTTP_403_FORBIDDEN)

        action = request.data.get('action')  # ACCEPTED, REJECTED, COUNTERED
        if action not in ['ACCEPTED', 'REJECTED', 'COUNTERED']:
            return Response({"detail": "Invalid action."}, status=status.HTTP_400_BAD_REQUEST)

        offer.status = action
        if action == 'COUNTERED':
            offer.counter_price_per_unit = request.data.get('counter_price_per_unit')
        offer.save()
        return Response(PriceOfferSerializer(offer).data)

class OrderListCreateView(generics.ListCreateAPIView):
    """
    Idempotent Order Checkout:
    - Safely handles offline PWA sync retries via `client_request_id`.
    - Deducts stock and initializes an EscrowLedger with a 4-digit delivery OTP.
    """
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(Q(buyer=user) | Q(farmer=user)).select_related('product', 'escrow_ledger')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        client_req_id = request.data.get('client_request_id')
        if client_req_id:
            existing = Order.objects.filter(client_request_id=client_req_id).first()
            if existing:
                return Response(OrderSerializer(existing).data, status=status.HTTP_200_OK)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = serializer.validated_data['product']
        qty = serializer.validated_data['quantity']

        if product.available_units < qty:
            return Response(
                {"detail": f"Only {product.available_units} {product.unit} available in stock."},
                status=status.HTTP_400_BAD_REQUEST
            )

        order = serializer.save(buyer=request.user, farmer=product.seller)

        # Deduct stock
        product.available_units -= qty
        if product.available_units == 0:
            product.is_active = False
        product.save(update_fields=['available_units', 'is_active'])

        # Initialize Escrow Ledger (5% platform commission, remainder split between farmer & transporter)
        produce_subtotal = order.agreed_unit_price * order.quantity
        commission = (produce_subtotal * Decimal('0.05')).quantize(Decimal('0.01'))
        net_farmer = produce_subtotal - commission

        EscrowLedger.objects.create(
            order=order,
            total_amount=order.total_price,
            net_farmer_payout=net_farmer,
            transporter_payout=order.delivery_fee,
            platform_commission=commission,
        )

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

class GroupBuyPoolListCreateView(generics.ListCreateAPIView):
    queryset = GroupBuyPool.objects.filter(status='OPEN').select_related('product', 'initiator')
    serializer_class = GroupBuyPoolSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        pool = serializer.save(initiator=self.request.user)
        initial_qty = int(self.request.data.get('initial_quantity', 1))
        GroupBuyContribution.objects.create(pool=pool, buyer=self.request.user, quantity=initial_qty)
        pool.current_quantity = initial_qty
        if pool.current_quantity >= pool.target_quantity:
            pool.status = 'MOQ_REACHED'
        pool.save()

class JoinGroupBuyPoolView(APIView):
    """Allows local buyers/retailers to contribute quantity to reach a farmer's wholesale MOQ."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pool_id):
        pool = get_object_or_404(GroupBuyPool, id=pool_id, status='OPEN')
        qty = int(request.data.get('quantity', 1))
        GroupBuyContribution.objects.create(pool=pool, buyer=request.user, quantity=qty)
        pool.current_quantity += qty
        if pool.current_quantity >= pool.target_quantity:
            pool.status = 'MOQ_REACHED'
        pool.save()
        return Response(GroupBuyPoolSerializer(pool).data)
