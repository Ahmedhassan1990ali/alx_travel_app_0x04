from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Listing, Booking, Payment
from .serializers import ListingSerializer, BookingSerializer, PaymentSerializer
from .tasks import send_booking_confirmation_email
import requests
from django.conf import settings

class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    
    def perform_create(self, serializer):
        booking = serializer.save()
        send_booking_confirmation_email.delay(booking.id)
        return booking

class PaymentViewSet(viewsets.ViewSet):
    
    @action(detail=False, methods=['post'])
    def initialize(self, request):
        booking_id = request.data.get('booking_id')
        booking = get_object_or_404(Booking, id=booking_id)
        
        chapa_url = f"{settings.CHAPA_BASE_URL}/transaction/initialize"
        headers = {
            'Authorization': f'Bearer {settings.CHAPA_SECRET_KEY}',
            'Content-Type': 'application/json'
        }
        payload = {
            'amount': str(booking.total_price),
            'currency': 'ETB',
            'email': request.user.email,
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'tx_ref': str(booking.id),
            'callback_url': f"{request.build_absolute_uri('/')}api/payments/verify/",
            'return_url': f"{request.build_absolute_uri('/')}booking-confirmation/",
        }
        
        try:
            response = requests.post(chapa_url, json=payload, headers=headers)
            response_data = response.json()
            
            if response.status_code == 200 and response_data['status'] == 'success':
                payment = Payment.objects.create(
                    booking=booking,
                    amount=booking.total_price,
                    chapa_transaction_ref=response_data['data']['transaction_ref'],
                    status='pending'
                )
                
                return Response({
                    'checkout_url': response_data['data']['checkout_url'],
                    'payment_id': payment.id
                })
            else:
                return Response(
                    {'error': 'Failed to initialize payment'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def verify(self, request):
        transaction_ref = request.data.get('transaction_ref')
        
        try:
            payment = Payment.objects.get(chapa_transaction_ref=transaction_ref)
            chapa_url = f"{settings.CHAPA_BASE_URL}/transaction/verify/{transaction_ref}"
            headers = {
                'Authorization': f'Bearer {settings.CHAPA_SECRET_KEY}'
            }
            
            response = requests.get(chapa_url, headers=headers)
            response_data = response.json()
            
            if response.status_code == 200 and response_data['status'] == 'success':
                payment.status = 'successful'
                payment.booking.status = 'confirmed'
                payment.booking.save()
                payment.save()
                return Response({'status': 'Payment verified successfully'})
            else:
                payment.status = 'failed'
                payment.save()
                return Response(
                    {'error': 'Payment verification failed'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Payment.DoesNotExist:
            return Response(
                {'error': 'Payment not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )