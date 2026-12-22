from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend

from .models import Category, ProductListing, ListingImage, SavedListing
from .serializers import CategorySerializer, ProductListingSerializer, ListingImageSerializer

class CategoryListView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class ProductListingListCreateView(generics.ListCreateAPIView):
    queryset = ProductListing.objects.filter(is_active=True).select_related(
        'seller', 'category', 'county', 'sub_county', 'market_center'
    ).prefetch_related('images')
    serializer_class = ProductListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'listing_type', 'category', 'quality_grade', 'is_organic',
        'harvest_status', 'is_perishable', 'county', 'sub_county', 'seller'
    ]
    search_fields = ['title', 'description', 'seller__full_name', 'county__name']
    ordering_fields = ['price_per_unit', 'created_at', 'expires_at']

    def perform_create(self, serializer):
        listing = serializer.save(seller=self.request.user)
        # Handle multiple uploaded photos in request.FILES.getlist('uploaded_images')
        uploaded_images = self.request.FILES.getlist('uploaded_images')
        for idx, img in enumerate(uploaded_images):
            ListingImage.objects.create(
                listing=listing,
                image=img,
                is_primary=(idx == 0)
            )

class ProductListingDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = ProductListing.objects.all()
    serializer_class = ProductListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = 'id'

    def perform_update(self, serializer):
        if serializer.instance.seller != self.request.user:
            raise permissions.PermissionDenied("You can only edit your own listings.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.seller != self.request.user:
            raise permissions.PermissionDenied("You can only delete your own listings.")
        instance.is_active = False
        instance.save(update_fields=['is_active'])

class ToggleSaveListingView(APIView):
    """Bookmark or unbookmark a produce listing for offline/later access."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, listing_id):
        listing = get_object_or_404(ProductListing, id=listing_id, is_active=True)
        saved_obj, created = SavedListing.objects.get_or_create(user=request.user, listing=listing)
        if not created:
            saved_obj.delete()
            return Response({"saved": False, "message": "Removed from saved items."})
        return Response({"saved": True, "message": "Saved to your offline market list."}, status=status.HTTP_201_CREATED)

class MySavedListingsView(generics.ListAPIView):
    serializer_class = ProductListingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ProductListing.objects.filter(saved_by__user=self.request.user, is_active=True)
