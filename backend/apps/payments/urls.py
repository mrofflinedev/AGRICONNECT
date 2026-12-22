from django.urls import path
from .views import (
    InitiateStkPushView,
    MpesaDarajaCallbackView,
    VerifyDeliveryOtpAndSplitPayoutView,
    FarmCreditLoanListCreateView,
)

urlpatterns = [
    path('mpesa/stk-push/', InitiateStkPushView.as_view(), name='mpesa-stk-push'),
    path('mpesa/callback/', MpesaDarajaCallbackView.as_view(), name='mpesa-callback'),
    path('escrow/<uuid:order_id>/verify-otp/', VerifyDeliveryOtpAndSplitPayoutView.as_view(), name='verify-delivery-otp'),
    path('bnpl-loans/', FarmCreditLoanListCreateView.as_view(), name='bnpl-loans'),
]
