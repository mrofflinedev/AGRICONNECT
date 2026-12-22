from django.urls import path
from .views import (
    CategoryListView,
    ProductListingListCreateView,
    ProductListingDetailView,
    ToggleSaveListingView,
    MySavedListingsView,
)

urlpatterns = [
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('listings/', ProductListingListCreateView.as_view(), name='listing-list-create'),
    path('listings/<uuid:id>/', ProductListingDetailView.as_view(), name='listing-detail'),
    path('listings/<uuid:listing_id>/save/', ToggleSaveListingView.as_view(), name='listing-toggle-save'),
    path('saved/', MySavedListingsView.as_view(), name='my-saved-listings'),
]
