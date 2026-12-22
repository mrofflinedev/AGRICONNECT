from django.urls import path
from .views import CountyListView, SubCountyListView, WardListView, MarketCenterListView

urlpatterns = [
    path('counties/', CountyListView.as_view(), name='county-list'),
    path('sub-counties/', SubCountyListView.as_view(), name='subcounty-list'),
    path('wards/', WardListView.as_view(), name='ward-list'),
    path('markets/', MarketCenterListView.as_view(), name='market-list'),
]
