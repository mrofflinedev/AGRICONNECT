from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Conversation, Message, ExternalNotificationLog
from .serializers import (
    ConversationSerializer,
    MessageSerializer,
    ExternalNotificationLogSerializer,
)

class ConversationListCreateView(generics.ListCreateAPIView):
    """Lists user's active 1-on-1 chats or starts/retrieves an existing thread."""
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Conversation.objects.filter(
            Q(participant_one=user) | Q(participant_two=user)
        )

    def create(self, request, *args, **kwargs):
        other_user_id = request.data.get('participant_two')
        listing_id = request.data.get('listing') or None

        existing = Conversation.objects.filter(
            (Q(participant_one=request.user, participant_two_id=other_user_id) |
             Q(participant_one_id=other_user_id, participant_two=request.user)),
            listing_id=listing_id
        ).first()

        if existing:
            return Response(
                ConversationSerializer(existing, context={'request': request}).data,
                status=status.HTTP_200_OK
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conv = serializer.save(participant_one=request.user)
        return Response(
            ConversationSerializer(conv, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

class ConversationMessagesView(generics.ListCreateAPIView):
    """Fetches messages in a thread (marking incoming ones read) and sends new messages/photos/offers."""
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_conversation(self):
        return get_object_or_404(
            Conversation,
            Q(participant_one=self.request.user) | Q(participant_two=self.request.user),
            id=self.kwargs['conversation_id']
        )

    def get_queryset(self):
        conv = self.get_conversation()
        # Mark incoming unread messages as read
        conv.messages.filter(is_read=False).exclude(sender=self.request.user).update(
            is_read=True, read_at=timezone.now()
        )
        return conv.messages.all()

    def create(self, request, *args, **kwargs):
        conv = self.get_conversation()
        client_msg_id = request.data.get('client_message_id')
        if client_msg_id:
            existing = Message.objects.filter(client_message_id=client_msg_id).first()
            if existing:
                return Response(MessageSerializer(existing).data, status=status.HTTP_200_OK)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        msg = serializer.save(conversation=conv, sender=request.user)
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)

class NotificationListView(generics.ListAPIView):
    """Lists in-app, SMS, and WhatsApp notification logs for the logged-in user."""
    serializer_class = ExternalNotificationLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ExternalNotificationLog.objects.filter(recipient=self.request.user)

class MarkNotificationsReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ExternalNotificationLog.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        return Response({"message": "All notifications marked as read."})
