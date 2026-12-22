from django.urls import path
from .views import (
    ConversationListCreateView,
    ConversationMessagesView,
    NotificationListView,
    MarkNotificationsReadView,
)

urlpatterns = [
    path('conversations/', ConversationListCreateView.as_view(), name='conversation-list-create'),
    path('conversations/<uuid:conversation_id>/messages/', ConversationMessagesView.as_view(), name='conversation-messages'),
    path('notifications/', NotificationListView.as_view(), name='notification-list'),
    path('notifications/mark-read/', MarkNotificationsReadView.as_view(), name='notifications-mark-read'),
]
