from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    CustomLoginView,
    RegisterView,
    CurrentUserProfileView,
    KYCSubmissionView,
    CompleteRoleProfileView,
    PublicUserListView,
    PublicUserDetailView,
    ToggleFollowUserView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='user-register'),
    path('login/', CustomLoginView.as_view(), name='user-login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('me/', CurrentUserProfileView.as_view(), name='user-me'),
    path('kyc/', KYCSubmissionView.as_view(), name='user-kyc'),
    path('complete-profile/', CompleteRoleProfileView.as_view(), name='complete-role-profile'),
    path('directory/', PublicUserListView.as_view(), name='user-directory'),
    path('<uuid:id>/', PublicUserDetailView.as_view(), name='user-public-detail'),
    path('<uuid:user_id>/follow/', ToggleFollowUserView.as_view(), name='user-toggle-follow'),
]
