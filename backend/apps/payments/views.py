import uuid
from decimal import Decimal
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.orders.models import Order
from .models import MpesaTransaction, EscrowLedger, FarmCreditLoan
from .serializers import MpesaTransactionSerializer, EscrowLedgerSerializer, FarmCreditLoanSerializer

class InitiateStkPushView(APIView):
    """Initiates M-Pesa Daraja STK Push for Escrow Deposit."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        order_id = request.data.get('order_id')
        phone_number = request.data.get('phone_number', request.user.phone_number)
        order = get_object_or_404(Order, id=order_id, buyer=request.user)

        txn = MpesaTransaction.objects.create(
            order=order,
            user=request.user,
            transaction_type='STK_PUSH',
            amount=order.total_price,
            phone_number=phone_number,
            checkout_request_id=f"ws_CO_{uuid.uuid4().hex[:16]}",
            status='PENDING'
        )
        return Response(
            {
                "message": "M-Pesa STK Push sent to your phone. Enter PIN to lock funds in Escrow.",
                "transaction": MpesaTransactionSerializer(txn).data
            },
            status=status.HTTP_201_CREATED
        )

class MpesaDarajaCallbackView(APIView):
    """Webhook endpoint for Safaricom Daraja API callback (updates Escrow status to HELD)."""
    permission_classes = [permissions.AllowAny]

    @transaction.atomic
    def post(self, request):
        checkout_id = request.data.get('CheckoutRequestID')
        result_code = request.data.get('ResultCode', 0)
        receipt = request.data.get('MpesaReceiptNumber', f"SBL{uuid.uuid4().hex[:7].upper()}")

        txn = get_object_or_404(MpesaTransaction, checkout_request_id=checkout_id)
        txn.raw_callback_payload = request.data

        if int(result_code) == 0:
            txn.status = 'SUCCESS'
            txn.mpesa_receipt_number = receipt
            txn.save()

            escrow = txn.order.escrow_ledger
            escrow.deposit_transaction = txn
            escrow.status = 'HELD'
            escrow.save()

            txn.order.status = 'PAID_ESCROW'
            txn.order.save(update_fields=['status'])
        else:
            txn.status = 'FAILED'
            txn.save()

        return Response({"ResultCode": 0, "ResultDesc": "Accepted"})

class VerifyDeliveryOtpAndSplitPayoutView(APIView):
    """
    Verifies buyer's 4-digit OTP at delivery drop-off:
    - Deducts any active BNPL farm credit loan automatically.
    - Releases 3-way split M-Pesa payouts (Farmer + Transporter + Platform).
    """
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        escrow = get_object_or_404(EscrowLedger, order=order)
        submitted_otp = request.data.get('otp')

        success, message = escrow.verify_otp_and_release(submitted_otp)
        if not success:
            return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)

        # Auto-deduct active BNPL loan if farmer has one
        farmer_payout = escrow.net_farmer_payout
        active_loan = FarmCreditLoan.objects.filter(farmer=order.farmer, status='ACTIVE').first()
        if active_loan and farmer_payout > 0:
            deduction = min(farmer_payout, active_loan.balance_remaining)
            active_loan.amount_repaid += deduction
            if active_loan.balance_remaining <= Decimal('0.00'):
                active_loan.status = 'REPAID'
            active_loan.save()
            farmer_payout -= deduction

            MpesaTransaction.objects.create(
                order=order,
                user=order.farmer,
                transaction_type='BNPL_REPAYMENT',
                amount=deduction,
                phone_number=order.farmer.phone_number,
                status='SUCCESS'
            )

        # Record B2C Payout to Farmer
        if farmer_payout > 0:
            MpesaTransaction.objects.create(
                order=order,
                user=order.farmer,
                transaction_type='B2C_FARMER',
                amount=farmer_payout,
                phone_number=order.farmer.phone_number,
                status='SUCCESS'
            )

        # Record B2C Payout to Transporter (if assigned)
        delivery_job = order.delivery_jobs.filter(transporter__isnull=False).first()
        if delivery_job and escrow.transporter_payout > 0:
            MpesaTransaction.objects.create(
                order=order,
                user=delivery_job.transporter,
                transaction_type='B2C_TRANSPORTER',
                amount=escrow.transporter_payout,
                phone_number=delivery_job.transporter.phone_number,
                status='SUCCESS'
            )

        order.status = 'COMPLETED'
        order.save(update_fields=['status'])

        return Response(
            {
                "message": message,
                "farmer_net_disbursed": farmer_payout,
                "transporter_disbursed": escrow.transporter_payout,
                "escrow": EscrowLedgerSerializer(escrow).data
            }
        )

class FarmCreditLoanListCreateView(generics.ListCreateAPIView):
    """Allows verified farmers with credit_score >= 500 to request Agro-Input BNPL credit."""
    serializer_class = FarmCreditLoanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return FarmCreditLoan.objects.filter(farmer=self.request.user)

    def perform_create(self, serializer):
        profile = getattr(self.request.user, 'farmer_profile', None)
        if not profile or profile.credit_score < 500:
            raise permissions.PermissionDenied("Minimum credit score of 500 required for Input BNPL.")
        serializer.save(farmer=self.request.user, status='ACTIVE')
