import uuid
from django.db import models
from django.conf import settings


class Conversation(models.Model):
    """1-on-1 chat thread between two AgriConnect users, optionally linked to a produce listing."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participant_one = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_started'
    )
    participant_two = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_received'
    )
    listing = models.ForeignKey(
        'marketplace.ProductListing',
        on_delete=models.SET_NULL,
        related_name='conversations',
        blank=True,
        null=True,
        help_text="Optional product context if chat started from a produce listing"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        unique_together = ('participant_one', 'participant_two', 'listing')

    def __str__(self):
        return f"Chat: {self.participant_one.full_name} & {self.participant_two.full_name}"


class Message(models.Model):
    MESSAGE_TYPE_CHOICES = [
        ('TEXT', 'Text Message'),
        ('IMAGE', 'Crop / Delivery Photo'),
        ('LOCATION', 'Pinned Farm / Drop-off Location'),
        ('OFFER_CARD', 'Interactive Price Offer Card'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    message_type = models.CharField(
        max_length=15,
        choices=MESSAGE_TYPE_CHOICES,
        default='TEXT'
    )
    content = models.TextField(blank=True, null=True)

    # Media & Location Attachments
    attachment = models.ImageField(
        upload_to='chat_attachments/',
        blank=True,
        null=True,
        help_text="Live crop photo or proof-of-condition image"
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    location_label = models.CharField(max_length=255, blank=True, null=True)

    # In-Chat Offer Card Link (Allows accepting/countering offers right inside the chat)
    price_offer = models.ForeignKey(
        'orders.PriceOffer',
        on_delete=models.SET_NULL,
        related_name='chat_messages',
        blank=True,
        null=True
    )

    # Offline Sync Idempotency & Read Receipts
    client_message_id = models.UUIDField(unique=True, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Keep parent conversation sorted to the top of the inbox
        self.conversation.save(update_fields=['updated_at'])

    def __str__(self):
        return f"{self.sender.full_name} ({self.message_type}): {str(self.content)[:30]}"


class ExternalNotificationLog(models.Model):
    """Tracks automated SMS (Africa's Talking), WhatsApp, and in-app alerts for offline/rural users."""
    CHANNEL_CHOICES = [
        ('IN_APP', 'In-App Notification'),
        ('SMS', 'SMS Gateway (Africa\'s Talking)'),
        ('WHATSAPP', 'WhatsApp Business API'),
    ]

    STATUS_CHOICES = [
        ('QUEUED', 'Queued'),
        ('SENT', 'Sent'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    channel = models.CharField(max_length=15, choices=CHANNEL_CHOICES, default='IN_APP')
    title = models.CharField(max_length=150)
    message_body = models.TextField()
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    provider_message_id = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='QUEUED')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.channel}] To {self.recipient.full_name}: {self.title}"
