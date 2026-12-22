from django.contrib import admin
from .models import User, KYCVerification, FarmerProfile, BuyerProfile, TransporterProfile, Follow

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone_number', 'role', 'kyc_status', 'has_blue_tick', 'county')
    list_filter = ('role', 'kyc_status', 'county')
    search_fields = ('full_name', 'email', 'phone_number')

@admin.register(KYCVerification)
class KYCVerificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'verification_type', 'applied_admin_role', 'status', 'submitted_at')
    list_filter = ('status', 'verification_type', 'applied_admin_role')
    search_fields = ('user__full_name', 'national_id_or_passport')

admin.site.register(FarmerProfile)
admin.site.register(BuyerProfile)
admin.site.register(TransporterProfile)
admin.site.register(Follow)
