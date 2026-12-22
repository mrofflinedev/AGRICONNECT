from django.urls import path
from .views import (
    PriceOfferListCreateView,
    RespondPriceOfferView,
    OrderListCreateView,
    GroupBuyPoolListCreateView,
    JoinGroupBuyPoolView,
)

urlpatterns = [
    path('offers/', PriceOfferListCreateView.as_view(), name='price-offer-list-create'),
    path('offers/<uuid:offer_id>/respond/', RespondPriceOfferView.as_view(), name='price-offer-respond'),
    path('', OrderListCreateView.as_view(), name='order-list-create'),
    path('group-buys/', GroupBuyPoolListCreateView.as_view(), name='group-buy-list-create'),
    path('group-buys/<uuid:pool_id>/join/', JoinGroupBuyPoolView.as_view(), name='group-buy-join'),
]
