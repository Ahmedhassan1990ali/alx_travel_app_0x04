from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ListingViewSet, BookingViewSet, PaymentViewSet

router = DefaultRouter()
router.register(r'listings', ListingViewSet)
router.register(r'bookings', BookingViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('payments/initialize/', PaymentViewSet.as_view({'post': 'initialize'}), name='payment-initialize'),
    path('payments/verify/', PaymentViewSet.as_view({'post': 'verify'}), name='payment-verify'),
]
