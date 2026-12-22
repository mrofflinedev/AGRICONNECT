from rest_framework import serializers
from .models import Category, ProductListing, ListingImage, SavedListing

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'parent', 'description', 'icon']

class ListingImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingImage
        fields = ['id', 'image', 'is_primary', 'uploaded_at']

class ProductListingSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source='seller.full_name', read_only=True)
    seller_has_blue_tick = serializers.BooleanField(source='seller.has_blue_tick', read_only=True)
    seller_profile_picture = serializers.ImageField(source='seller.profile_picture', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    county_name = serializers.CharField(source='county.name', read_only=True)
    sub_county_name = serializers.CharField(source='sub_county.name', read_only=True)
    market_center_name = serializers.CharField(source='market_center.name', read_only=True, default=None)
    images = ListingImageSerializer(many=True, read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProductListing
        fields = [
            'id', 'seller', 'seller_name', 'seller_has_blue_tick', 'seller_profile_picture',
            'category', 'category_name', 'listing_type', 'title', 'description', 'voice_note',
            'price_per_unit', 'unit', 'available_units', 'minimum_order_quantity',
            'quality_grade', 'is_organic', 'harvest_status', 'harvest_date',
            'inputs_used', 'traceability_qr', 'is_perishable', 'expires_at', 'is_expired',
            'county', 'county_name', 'sub_county', 'sub_county_name',
            'market_center', 'market_center_name', 'images', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'seller', 'traceability_qr', 'created_at', 'updated_at']
