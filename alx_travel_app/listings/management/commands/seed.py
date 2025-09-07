# listings/management/commands/seed.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from listings.models import Listing, Booking, Review, Payment
import random
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Seed database with sample data'
    
    def add_arguments(self, parser):
        parser.add_argument('--mode', type=str, help='Refresh or clear mode')
    
    def handle(self, *args, **options):
        mode = options.get('mode', 'refresh')
        self.stdout.write('Seeding data...')
        
        # Clear existing data in reverse order of dependencies
        if mode == 'refresh':
            Payment.objects.all().delete()
            Review.objects.all().delete()
            Booking.objects.all().delete()
            Listing.objects.all().delete()
            User.objects.exclude(is_superuser=True).delete()
        
        # Create users first
        host_user, created = User.objects.get_or_create(
            username='hostuser',
            defaults={
                'email': 'host@example.com',
                'first_name': 'Host',
                'last_name': 'User'
            }
        )
        if created:
            host_user.set_password('hostpassword')
            host_user.save()
        
        # Create listings
        listings_data = [
            {
                'title': 'Beachfront Villa with Ocean View',
                'description': 'Beautiful villa located right on the beach with stunning ocean views.',
                'address': '123 Beach Road',
                'city': 'Mombasa',
                'price_per_night': 25000,
                'property_type': 'villa',
                'num_bedrooms': 3,
                'num_bathrooms': 2,
                'max_guests': 6,
                'amenities': ['WiFi', 'Swimming Pool', 'Air Conditioning', 'TV', 'Kitchen'],
                'host': host_user
            },
            # Add more listing data...
        ]
        
        listings = []
        for listing_data in listings_data:
            listing, created = Listing.objects.get_or_create(
                title=listing_data['title'],
                defaults=listing_data
            )
            listings.append(listing)
            if created:
                self.stdout.write(f'Created listing: {listing.title}')
        
        # Create bookings
        for i in range(10):
            booking = Booking.objects.create(
                listing=random.choice(listings),
                user=host_user,
                check_in=datetime.now().date(),
                check_out=datetime.now().date() + timedelta(days=random.randint(1, 7)),
                total_price=random.randint(5000, 25000),
                status=random.choice(['pending', 'confirmed', 'completed'])
            )
            self.stdout.write(f'Created booking: {booking.id}')
        
        self.stdout.write(self.style.SUCCESS('Database seeding completed successfully!'))