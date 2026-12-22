from django.urls import path
from .views import (
    GroupageTripListCreateView,
    DeliveryJobListCreateView,
    SubmitTransportBidView,
    AcceptTransportBidView,
    UpdateDeliveryMilestoneView,
)

urlpatterns = [
    path('groupage-trips/', GroupageTripListCreateView.as_view(), name='groupage-trips'),
    path('jobs/', DeliveryJobListCreateView.as_view(), name='delivery-jobs'),
    path('bids/', SubmitTransportBidView.as_view(), name='submit-transport-bid'),
    path('bids/<uuid:bid_id>/accept/', AcceptTransportBidView.as_view(), name='accept-transport-bid'),
    path('jobs/<uuid:job_id>/milestone/', UpdateDeliveryMilestoneView.as_view(), name='update-delivery-milestone'),
]
