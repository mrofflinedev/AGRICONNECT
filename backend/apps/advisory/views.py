from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend

from .models import MarketPriceBenchmark, CropDiseaseScan, SeasonalCropCalendar, AdvisoryPost, PostComment
from .serializers import (
    MarketPriceBenchmarkSerializer,
    CropDiseaseScanSerializer,
    SeasonalCropCalendarSerializer,
    AdvisoryPostSerializer,
    PostCommentSerializer,
)

class MarketPriceHeatmapView(generics.ListCreateAPIView):
    """County-by-county wholesale price index for the Regional Price Heatmap."""
    queryset = MarketPriceBenchmark.objects.all()
    serializer_class = MarketPriceBenchmarkSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['commodity_name', 'county', 'category', 'effective_date']

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)

class CropDiseaseScanListCreateView(generics.ListCreateAPIView):
    """Uploads a diseased leaf photo and populates initial AI diagnosis fields."""
    serializer_class = CropDiseaseScanSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return CropDiseaseScan.objects.filter(farmer=self.request.user)

    def perform_create(self, serializer):
        crop = serializer.validated_data.get('crop_name', 'Crop')
        serializer.save(
            farmer=self.request.user,
            detected_condition=f"Suspected {crop} Fungal Blight (Pending Expert/Model Review)",
            confidence_score=87.50,
            severity='MODERATE',
            diagnosis_summary="Early leaf lesions detected. Isolate affected plants and improve airflow.",
            organic_treatment="Apply neem oil spray or copper-based organic fungicide early morning.",
            chemical_treatment="Apply Mancozeb or Metalaxyl-based fungicide per agrovet dosage."
        )

class SeasonalCalendarListView(generics.ListAPIView):
    queryset = SeasonalCropCalendar.objects.all()
    serializer_class = SeasonalCropCalendarSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['county', 'category', 'phase']

class AdvisoryPostListCreateView(generics.ListCreateAPIView):
    queryset = AdvisoryPost.objects.filter(is_published=True)
    serializer_class = AdvisoryPostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['language']

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class PostCommentCreateView(generics.CreateAPIView):
    serializer_class = PostCommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        post = get_object_or_404(AdvisoryPost, id=self.kwargs['post_id'])
        serializer.save(commenter=self.request.user, post=post)
