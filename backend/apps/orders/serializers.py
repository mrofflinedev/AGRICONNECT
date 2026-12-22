from rest_framework import serializers
from .models import PriceOffer, Order, GroupBuyPool, GroupBuyContribution

class PriceOfferSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    buyer_name = serializers.CharField(source='buyer.full_name', read_only=True)

    class Meta:
        model = PriceOffer
        fields = [
            'id', 'product', 'product_title', 'buyer', 'buyer_name',
            'quantity', 'offered_price_per_unit', 'counter_price_per_unit',
            'message', 'status', 'client_request_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'buyer', 'status', 'counter_price_per_unit', 'created_at', 'updated_at']

class OrderSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    product_unit = serializers.CharField(source='product.unit', read_only=True)
    buyer_name = serializers.CharField(source='buyer.full_name', read_only=True)
    farmer_name = serializers.CharField(source='farmer.full_name', read_only=True)
    delivery_otp = serializers.CharField(source='escrow_ledger.delivery_otp', read_only=True, default=None)
    escrow_status = serializers.CharField(source='escrow_ledger.status', read_only=True, default=None)

    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'order_type', 'product', 'product_title',
            'product_unit', 'buyer', 'buyer_name', 'farmer', 'farmer_name',
            'quantity', 'agreed_unit_price', 'delivery_fee', 'total_price',
            'delivery_county', 'delivery_sub_county', 'delivery_market_center',
            'delivery_address_notes', 'expected_delivery_date',
            'client_request_id', 'created_offline', 'status',
            'delivery_otp', 'escrow_status', 'created_at'
        ]
        read_only_fields = ['id', 'order_number', 'buyer', 'farmer', 'total_price', 'status', 'created_at']

class GroupBuyContributionSerializer(serializers.ModelSerializer):
    buyer_name = serializers.CharField(source='buyer.full_name', read_only=True)

    class Meta:
        model = GroupBuyContribution
        fields = ['id', 'buyer', 'buyer_name', 'quantity', 'amount_paid', 'joined_at']
        read_only_fields = ['id', 'buyer', 'joined_at']

class GroupBuyPoolSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    initiator_name = serializers.CharField(source='initiator.full_name', read_only=True)
    contributions = GroupBuyContributionSerializer(many=True, read_only=True)

    class Meta:
        model = GroupBuyPool
        fields = [
            'id', 'product', 'product_title', 'initiator', 'initiator_name',
            'target_quantity', 'current_quantity', 'delivery_sub_county',
            'deadline', 'status', 'contributions', 'created_at'
        ]
        read_only_fields = ['id', 'initiator', 'current_quantity', 'status', 'created_at']
