from django.contrib import admin
from .models import DisputeTicket, AdminAuditLog, RegionalBroadcast

admin.site.register(DisputeTicket)
admin.site.register(AdminAuditLog)
admin.site.register(RegionalBroadcast)
