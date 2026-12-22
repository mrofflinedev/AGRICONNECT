from django.contrib import admin
from .models import PriceOffer, Order, GroupBuyPool, GroupBuyContribution

admin.site.register(PriceOffer)
admin.site.register(Order)
admin.site.register(GroupBuyPool)
admin.site.register(GroupBuyContribution)
