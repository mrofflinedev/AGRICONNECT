from django.urls import path
from .views import (
    MarketPriceHeatmapView,
    CropDiseaseScanListCreateView,
    SeasonalCalendarListView,
    AdvisoryPostListCreateView,
    PostCommentCreateView,
)

urlpatterns = [
    path('price-heatmap/', MarketPriceHeatmapView.as_view(), name='price-heatmap'),
    path('disease-scanner/', CropDiseaseScanListCreateView.as_view(), name='disease-scanner'),
    path('seasonal-calendar/', SeasonalCalendarListView.as_view(), name='seasonal-calendar'),
    path('posts/', AdvisoryPostListCreateView.as_view(), name='advisory-post-list'),
    path('posts/<uuid:post_id>/comment/', PostCommentCreateView.as_view(), name='advisory-post-comment'),
]
