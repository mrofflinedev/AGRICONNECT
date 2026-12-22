from rest_framework import serializers
from .models import GroupageTrip, DeliveryJob, TransportBid, TrackingMilestone

class GroupageTripSerializer(serializers.ModelSerializer):
    transporter_name = serializers.CharField(source='transporter.full_name', read_only=True)
    origin_sub_county_name = serializers.CharField(source='origin_sub_county.name', read_only=True)
    destination_county_name = serializers.CharField(source='destination_county.name', read_only=True)
    remaining_capacity_kg = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = GroupageTrip
        fields = [
            'id', 'transporter', 'transporter_name', 'origin_county',
            'origin_sub_county', 'origin_sub_county_name', 'origin_market_center',
            'destination_county', 'destination_county_name', 'destination_hub',
            'total_capacity_kg', 'booked_weight_kg', 'remaining_capacity_kg',
            'rate_per_kg', 'departure_time', 'is_return_load', 'status', 'created_at'
        ]
        read_only_fields = ['id', 'transporter', 'booked_weight_kg', 'status', 'created_at']

class TrackingMilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrackingMilestone
        fields = ['id', 'milestone_type', 'location_name', 'description', 'timestamp']

class TransportBidSerializer(serializers.ModelSerializer):
    transporter_name = serializers.CharField(source='transporter.full_name', read_only=True)
    transporter_has_blue_tick = serializers.BooleanField(source='transporter.has_blue_tick', read_only=True)

    class Meta:
        model = TransportBid
        fields = [
            'id', 'delivery_job', 'transporter', 'transporter_name',
            'transporter_has_blue_tick', 'bid_amount', 'estimated_arrival_hours',
            'notes', 'status', 'created_at'
        ]
        read_only_fields = ['id', 'transporter', 'status', 'created_at']

class DeliveryJobSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source='order.order_number', read_only=True)
    transporter_name = serializers.CharField(source='transporter.full_name', read_only=True, default=None)
    tracking_milestones = TrackingMilestoneSerializer(many=True, read_only=True)
    bids = TransportBidSerializer(many=True, read_only=True)

    class Meta:
        model = DeliveryJob
        fields = [
            'id', 'order', 'order_number', 'transporter', 'transporter_name',
            'groupage_trip', 'status', 'pickup_county', 'pickup_location',
            'dropoff_county', 'dropoff_location', 'estimated_weight_kg',
            'agreed_transport_fee', 'scheduled_pickup_time', 'actual_pickup_time',
            'actual_delivery_time', 'proof_of_delivery_photo',
            'tracking_milestones', 'bids', 'created_at'
        ]
        read_only_fields = ['id', 'actual_pickup_time', 'actual_delivery_time', 'created_at']
