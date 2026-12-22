from django.contrib import admin
from .models import MarketPriceBenchmark, CropDiseaseScan, SeasonalCropCalendar, AdvisoryPost, PostComment

admin.site.register(MarketPriceBenchmark)
admin.site.register(CropDiseaseScan)
admin.site.register(SeasonalCropCalendar)
admin.site.register(AdvisoryPost)
admin.site.register(PostComment)
