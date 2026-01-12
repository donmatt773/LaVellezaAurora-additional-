from django.core.management.base import BaseCommand
from main.models import Booking
from decimal import Decimal


class Command(BaseCommand):
    help = 'Fix booking discount calculations for existing bookings'

    def handle(self, *args, **options):
        # Get all bookings with special offers
        bookings_with_offers = Booking.objects.filter(special_offer__isnull=False)
        
        fixed_count = 0
        for booking in bookings_with_offers:
            # Calculate correct values
            nights = (booking.departure_date - booking.arrival_date).days
            if nights <= 0:
                nights = 1
            
            # Calculate original price from room base price
            correct_original_price = booking.room.price * Decimal(str(nights))
            
            # Calculate discount
            if booking.special_offer.discount_type == 'percentage':
                discount_amount = correct_original_price * (booking.special_offer.discount_value / Decimal('100'))
            else:  # fixed amount
                discount_amount = booking.special_offer.discount_value
            
            # Calculate final price
            correct_total_payment = correct_original_price - discount_amount
            if correct_total_payment < 0:
                correct_total_payment = Decimal('0')
            
            # Check if values need updating
            needs_update = False
            if booking.original_price != correct_original_price:
                self.stdout.write(f"Booking {booking.id}: original_price {booking.original_price} -> {correct_original_price}")
                booking.original_price = correct_original_price
                needs_update = True
            
            if booking.discount_amount != discount_amount:
                self.stdout.write(f"Booking {booking.id}: discount_amount {booking.discount_amount} -> {discount_amount}")
                booking.discount_amount = discount_amount
                needs_update = True
            
            if booking.total_payment != correct_total_payment:
                self.stdout.write(f"Booking {booking.id}: total_payment {booking.total_payment} -> {correct_total_payment}")
                booking.total_payment = correct_total_payment
                needs_update = True
            
            if needs_update:
                booking.save()
                fixed_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'Successfully fixed {fixed_count} bookings'))
