from django.contrib import admin
from .models import Category, ProductListing, ListingImage, SavedListing

admin.site.register(Category)
admin.site.register(ProductListing)
admin.site.register(ListingImage)
admin.site.register(SavedListing)
