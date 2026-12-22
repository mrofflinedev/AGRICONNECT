from rest_framework import serializers
from .models import Conversation, Message, ExternalNotificationLog

class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)
    sender_blue_tick = serializers.BooleanField(source='sender.has_blue_tick', read_only=True)

    class Meta:
        model = Message
        fields = [
            'id', 'conversation', 'sender', 'sender_name', 'sender_blue_tick',
            'message_type', 'content', 'attachment', 'latitude', 'longitude',
            'location_label', 'price_offer', 'client_message_id',
            'is_read', 'read_at', 'created_at'
        ]
        read_only_fields = ['id', 'sender', 'is_read', 'read_at', 'created_at']

class ConversationSerializer(serializers.ModelSerializer):
    participant_one_name = serializers.CharField(source='participant_one.full_name', read_only=True)
    participant_two_name = serializers.CharField(source='participant_two.full_name', read_only=True)
    listing_title = serializers.CharField(source='listing.title', read_only=True, default=None)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            'id', 'participant_one', 'participant_one_name',
            'participant_two', 'participant_two_name',
            'listing', 'listing_title', 'last_message',
            'unread_count', 'updated_at'
        ]
        read_only_fields = ['id', 'participant_one', 'updated_at']

    def get_last_message(self, obj):
        msg = obj.messages.last()
        return MessageSerializer(msg).data if msg else None

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.messages.filter(is_read=False).exclude(sender=request.user).count()
        return 0

class ExternalNotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalNotificationLog
        fields = ['id', 'channel', 'title', 'message_body', 'status', 'is_read', 'created_at']
