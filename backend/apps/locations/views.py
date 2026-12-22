from rest_framework import generics, permissions
from .models import County, SubCounty, Ward, MarketCenter
from .serializers import (
    CountySerializer,
    SubCountySerializer,
    WardSerializer,
    MarketCenterSerializer,
)

class CountyListView(generics.ListAPIView):
    queryset = County.objects.all()
    serializer_class = CountySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

class SubCountyListView(generics.ListAPIView):
    serializer_class = SubCountySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        qs = SubCounty.objects.all()
        county_id = self.request.query_params.get('county')
        if county_id:
            qs = qs.filter(county_id=county_id)
        return qs

class WardListView(generics.ListAPIView):
    serializer_class = WardSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        qs = Ward.objects.all()
        sub_county_id = self.request.query_params.get('sub_county')
        if sub_county_id:
            qs = qs.filter(sub_county_id=sub_county_id)
        return qs

class MarketCenterListView(generics.ListAPIView):
    serializer_class = MarketCenterSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        qs = MarketCenter.objects.all()
        sub_county_id = self.request.query_params.get('sub_county')
        ward_id = self.request.query_params.get('ward')
        county_id = self.request.query_params.get('county')
        if county_id:
            qs = qs.filter(sub_county__county_id=county_id)
        if sub_county_id:
            qs = qs.filter(sub_county_id=sub_county_id)
        if ward_id:
            qs = qs.filter(ward_id=ward_id)
        return qs
