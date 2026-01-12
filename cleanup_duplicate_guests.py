"""
Script to clean up duplicate Guest records by merging them based on email.
This will keep the oldest guest record and reassign all bookings to it.
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')
django.setup()

from main.models import Guest, Booking
from django.db.models import Count

def cleanup_duplicate_guests():
    """Find and merge duplicate guest records based on email"""
    
    # Find emails that have multiple guest records
    duplicate_emails = Guest.objects.values('email').annotate(
        count=Count('id')
    ).filter(count__gt=1)
    
    if not duplicate_emails:
        print("No duplicate guest records found!")
        return
    
    print(f"Found {len(duplicate_emails)} emails with duplicate records\n")
    
    total_merged = 0
    
    for dup in duplicate_emails:
        email = dup['email']
        count = dup['count']
        
        # Get all guest records with this email, ordered by creation date
        guests = Guest.objects.filter(email=email).order_by('id')
        
        # Keep the first (oldest) record
        primary_guest = guests.first()
        duplicate_guests = guests[1:]
        
        print(f"Email: {email}")
        print(f"  Keeping Guest ID {primary_guest.id}: {primary_guest.first_name} {primary_guest.last_name}")
        print(f"  Merging {len(duplicate_guests)} duplicate(s):")
        
        # Reassign all bookings from duplicates to the primary guest
        for dup_guest in duplicate_guests:
            booking_count = Booking.objects.filter(guest=dup_guest).count()
            print(f"    - Guest ID {dup_guest.id} ({booking_count} bookings)")
            
            # Update all bookings to point to primary guest
            Booking.objects.filter(guest=dup_guest).update(guest=primary_guest)
            
            # Delete the duplicate guest record
            dup_guest.delete()
            total_merged += 1
        
        print()
    
    print(f"Cleanup complete! Merged {total_merged} duplicate guest records.")
    
    # Show final count
    total_guests = Guest.objects.count()
    print(f"Total unique guests remaining: {total_guests}")

if __name__ == '__main__':
    print("=" * 60)
    print("Guest Duplicate Cleanup Script")
    print("=" * 60)
    print()
    
    response = input("This will merge duplicate guest records. Continue? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        cleanup_duplicate_guests()
    else:
        print("Cleanup cancelled.")
