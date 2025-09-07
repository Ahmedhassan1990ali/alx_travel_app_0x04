from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Booking

@shared_task
def send_booking_confirmation_email(booking_id):
    try:
        booking = Booking.objects.get(id=booking_id)
        subject = f'Booking Confirmation - {booking.listing.title}'
        message = f"""
        Dear {booking.user.username},
        
        Thank you for your booking!
        
        Booking Details:
        - Property: {booking.listing.title}
        - Check-in: {booking.check_in}
        - Check-out: {booking.check_out}
        - Total Price: {booking.total_price}
        
        Best regards,
        ALX Travel Team
        """
        
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [booking.user.email],
            fail_silently=False,
        )
        
        return f"Email sent to {booking.user.email}"
    except Booking.DoesNotExist:
        return "Booking not found"