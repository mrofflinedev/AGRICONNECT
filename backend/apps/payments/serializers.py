from rest_framework import serializers
from .models import MpesaTransaction, EscrowLedger, FarmCreditLoan

class MpesaTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MpesaTransaction
        fields = [
            'id', 'transaction_id', 'order', 'user', 'transaction_type',
            'amount', 'phone_number', 'status', 'mpesa_receipt_number', 'created_at'
        ]
        read_only_fields = ['id', 'transaction_id', 'user', 'status', 'mpesa_receipt_number', 'created_at']

class EscrowLedgerSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source='order.order_number', read_only=True)

    class Meta:
        model = EscrowLedger
        fields = [
            'id', 'order', 'order_number', 'total_amount', 'net_farmer_payout',
            'transporter_payout', 'platform_commission', 'delivery_otp',
            'otp_verified', 'status', 'is_released', 'released_at'
        ]

class FarmCreditLoanSerializer(serializers.ModelSerializer):
    balance_remaining = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = FarmCreditLoan
        fields = [
            'id', 'farmer', 'input_order', 'principal_amount',
            'amount_repaid', 'balance_remaining', 'due_date', 'status', 'created_at'
        ]
        read_only_fields = ['id', 'farmer', 'amount_repaid', 'status', 'created_at']
