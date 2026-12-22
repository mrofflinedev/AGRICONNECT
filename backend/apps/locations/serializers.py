from rest_framework import serializers
from .models import County, SubCounty, Ward, MarketCenter


class CountySerializer(serializers.ModelSerializer):
    class Meta:
        model = County
        fields = ['id', 'code', 'name', 'region']


class SubCountySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCounty
        fields = ['id', 'county', 'name']


class WardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ward
        fields = ['id', 'sub_county', 'name']


class MarketCenterSerializer(serializers.ModelSerializer):
    class Meta:
        model = MarketCenter
        fields = ['id', 'sub_county', 'ward', 'name', 'primary_market_day', 'secondary_market_day']
