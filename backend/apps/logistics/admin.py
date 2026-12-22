from django.contrib import admin
from .models import GroupageTrip, DeliveryJob, TransportBid, TrackingMilestone

admin.site.register(GroupageTrip)
admin.site.register(DeliveryJob)
admin.site.register(TransportBid)
admin.site.register(TrackingMilestone)
