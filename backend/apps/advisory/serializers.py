from rest_framework import serializers
from .models import MarketPriceBenchmark, CropDiseaseScan, SeasonalCropCalendar, AdvisoryPost, PostComment

class MarketPriceBenchmarkSerializer(serializers.ModelSerializer):
    county_name = serializers.CharField(source='county.name', read_only=True)
    market_name = serializers.CharField(source='market_center.name', read_only=True, default=None)

    class Meta:
        model = MarketPriceBenchmark
        fields = [
            'id', 'category', 'commodity_name', 'county', 'county_name',
            'market_center', 'market_name', 'average_price_per_unit',
            'unit', 'effective_date'
        ]

class CropDiseaseScanSerializer(serializers.ModelSerializer):
    class Meta:
        model = CropDiseaseScan
        fields = [
            'id', 'farmer', 'crop_name', 'leaf_image', 'detected_condition',
            'confidence_score', 'severity', 'diagnosis_summary',
            'organic_treatment', 'chemical_treatment',
            'recommended_input_category', 'scanned_at'
        ]
        read_only_fields = [
            'id', 'farmer', 'detected_condition', 'confidence_score',
            'severity', 'diagnosis_summary', 'organic_treatment',
            'chemical_treatment', 'scanned_at'
        ]

class SeasonalCropCalendarSerializer(serializers.ModelSerializer):
    county_name = serializers.CharField(source='county.name', read_only=True)

    class Meta:
        model = SeasonalCropCalendar
        fields = ['id', 'crop_name', 'category', 'county', 'county_name', 'start_month', 'end_month', 'phase', 'notes']

class PostCommentSerializer(serializers.ModelSerializer):
    commenter_name = serializers.CharField(source='commenter.full_name', read_only=True, default='User')

    class Meta:
        model = PostComment
        fields = ['id', 'post', 'commenter', 'commenter_name', 'content', 'created_at']
        read_only_fields = ['id', 'post', 'commenter', 'created_at']

class AdvisoryPostSerializer(serializers.ModelSerializer):
    comments = PostCommentSerializer(many=True, read_only=True)

    class Meta:
        model = AdvisoryPost
        fields = ['id', 'title', 'content', 'language', 'cover_image', 'author', 'is_published', 'comments', 'created_at']
        read_only_fields = ['id', 'author', 'created_at']
