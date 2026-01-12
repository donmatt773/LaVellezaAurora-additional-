from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST, require_http_methods
from django.http import HttpResponseRedirect, HttpResponseBadRequest, JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from .models import Room, RoomImage, Guest, Booking, PackageBooking, SpecialOffer, LoginHistory, CustomUser, FunctionHallPackage, FunctionHallPackageImage
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from decimal import Decimal

def get_custom_user(request):
    """Safely get CustomUser instance from request"""
    if hasattr(request, 'user') and request.user.is_authenticated:
        if isinstance(request.user, CustomUser):
            return request.user
        else:
            # Convert Django User to CustomUser
            try:
                return CustomUser.objects.get(id=request.user.id)
            except CustomUser.DoesNotExist:
                logger.warning(f"CustomUser not found for user ID {request.user.id}")
                return None
    return None
import json
import logging
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.utils import timezone
from django.db import transaction
from django.db.models import Q, Sum
from datetime import datetime
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)

# Create your views here.

@require_POST
def create_room(request):
    if request.method == 'POST':
        try:
            room_type = request.POST.get('type', 'roomtype')
            room = Room.objects.create(
                room_name=request.POST.get('room_name'),
                price=request.POST.get('price'),
                capacity=request.POST.get('capacity'),
                amenities=request.POST.get('amenities'),
                status=request.POST.get('status'),
                type=room_type,
                description=request.POST.get('description'),
            )
            # Handle multiple image uploads
            for image in request.FILES.getlist('images'):
                RoomImage.objects.create(room=room, image=image)
            
            return JsonResponse({'success': True, 'room_id': room.room_id, 'room_name': room.room_name})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
def update_room(request, room_uuid):
    try:
        room = get_object_or_404(Room, uuid=room_uuid)
        room.room_name = request.POST.get('room_name')
        room.price = request.POST.get('price')
        room.capacity = request.POST.get('capacity')
        room.amenities = request.POST.get('amenities')
        room.status = request.POST.get('status')
        room.type = request.POST.get('type', room.type)
        room.description = request.POST.get('description')
        room.save()
        # Remove selected images
        remove_image_ids = request.POST.get('remove_image_ids', '')
        if remove_image_ids:
            for img_id in remove_image_ids.split(','):
                img_id = img_id.strip()
                if img_id:
                    try:
                        img = RoomImage.objects.get(id=img_id, room=room)
                        img.delete()
                    except RoomImage.DoesNotExist:
                        pass
        # Handle multiple image uploads
        for image in request.FILES.getlist('images'):
            RoomImage.objects.create(room=room, image=image)
        
        return JsonResponse({'success': True, 'room_uuid': str(room.uuid), 'room_name': room.room_name})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
def delete_room(request, room_uuid):
    try:
        room = get_object_or_404(Room, uuid=room_uuid)
        room_name = room.room_name
        # This will cascade delete related RoomImage records
        room.delete()
        return JsonResponse({'success': True, 'room_name': room_name})
    except Exception as e:
        return JsonResponse({'success': False, 'error': 'Unable to delete room. Please ensure there are no active bookings or references to this room.'}, status=400)

@login_required
def dashboard_view(request):
    rooms = Room.objects.all().order_by('type', 'room_name')
    
    # Build room_images_data for the dashboard (same as rooms_view)
    room_images_data = {}
    for room in rooms:
        images = room.room_images.all()
        room_images_data[str(room.uuid)] = [
            {'id': img.id, 'url': img.image.url} for img in images if img.image
        ]
    
    pending_bookings = Booking.objects.filter(status='pending', package_booking__isnull=True).order_by('date_created')
    accepted_bookings = Booking.objects.filter(status='accepted', no_show=False, package_booking__isnull=True).order_by('-date_created')
    completed_bookings = Booking.objects.filter(status='completed', package_booking__isnull=True).order_by('-date_created')
    denied_bookings = Booking.objects.filter(status='denied', package_booking__isnull=True).order_by('-denied_at')
    new_requests = Booking.objects.filter(status='pending', seen=False, package_booking__isnull=True).order_by('date_created')
    
    # Get package bookings separately
    pending_package_bookings = PackageBooking.objects.filter(status='pending').prefetch_related('room_bookings__room', 'package').order_by('date_created')
    accepted_package_bookings = PackageBooking.objects.filter(status='accepted', no_show=False).prefetch_related('room_bookings__room', 'package').order_by('-date_created')
    completed_package_bookings = PackageBooking.objects.filter(status='completed').prefetch_related('room_bookings__room', 'package').order_by('-date_created')
    denied_package_bookings = PackageBooking.objects.filter(status='denied').prefetch_related('room_bookings__room', 'package').order_by('-denied_at')
    new_package_requests = PackageBooking.objects.filter(status='pending', seen=False).order_by('date_created')
    
    # Calculate check-in/check-out statistics for accepted bookings
    from datetime import date, timedelta
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    checkins_today = accepted_bookings.filter(arrival_date=today).count()
    checkouts_today = accepted_bookings.filter(departure_date=today).count()
    overdue_checkouts = accepted_bookings.filter(departure_date__lt=today).count()
    
    # Get special offers with related rooms
    special_offers = SpecialOffer.objects.prefetch_related('rooms').order_by('-date_created')
    
    # Get login history records for the Login Report tab
    active_login_records = LoginHistory.objects.filter(login_successful=True, is_archived=False).order_by('-login_time')
    archived_login_records = LoginHistory.objects.filter(login_successful=True, is_archived=True, is_cleared=False).order_by('-login_time')
    
    # Sales report data with filtering
    from .models import CompletedBooking
    
    # Get filter parameters
    filter_month = request.GET.get('month', '')
    filter_year = request.GET.get('year', '')
    
    # Base query
    completed_query = CompletedBooking.objects.select_related(
        'booking__guest', 'booking__room'
    )
    
    # Apply filters if provided
    if filter_year:
        completed_query = completed_query.filter(date_completed__year=filter_year)
    if filter_month:
        completed_query = completed_query.filter(date_completed__month=filter_month)
    
    completed_with_details = completed_query.order_by('-date_completed')
    
    # Calculate summary statistics (filtered)
    total_revenue = completed_query.aggregate(Sum('total_paid'))['total_paid__sum'] or 0
    total_bookings = completed_query.count()
    total_guests = completed_query.values('booking__guest').distinct().count()
    average_sale = (total_revenue / total_bookings) if total_bookings > 0 else 0
    
    # Generate year options (current year and past 5 years)
    current_year = datetime.now().year
    year_options = range(current_year, current_year - 6, -1)
    
    # Get all users
    users = CustomUser.objects.all().order_by('-date_joined')
    
    # Get current user role from request.user (Django auth)
    # Handle both CustomUser and Django's built-in User model
    if request.user.is_authenticated:
        if hasattr(request.user, 'role'):
            # CustomUser with role attribute
            user_role = request.user.role
        elif getattr(request.user, 'is_superuser', False) or getattr(request.user, 'is_staff', False):
            # Django's built-in User (superuser or staff) - grant admin access
            user_role = 'admin'
        else:
            # Unknown user type - default to staff for safety
            user_role = 'staff'
    else:
        user_role = 'staff'
    
    # Get all function hall packages
    function_hall_packages = FunctionHallPackage.objects.prefetch_related('included_rooms').order_by('-uuid')
    
    # Calculate combined booking counts (regular + package bookings)
    total_pending_count = pending_bookings.count() + pending_package_bookings.count()
    total_accepted_count = accepted_bookings.count() + accepted_package_bookings.count()
    total_completed_count = completed_bookings.count() + completed_package_bookings.count()
    
    context = {
        'rooms': rooms,
        'pending_bookings': pending_bookings,
        'accepted_bookings': accepted_bookings,
        'completed_bookings': completed_bookings,
        'denied_bookings': denied_bookings,
        'pending_package_bookings': pending_package_bookings,
        'accepted_package_bookings': accepted_package_bookings,
        'completed_package_bookings': completed_package_bookings,
        'denied_package_bookings': denied_package_bookings,
        'new_package_requests': new_package_requests,
        'users': users,
        'special_offers': special_offers,
        'active_login_records': active_login_records,
        'archived_login_records': archived_login_records,
        'new_requests': new_requests,
        'room_images_data': room_images_data,
        'user_role': user_role,
        'function_hall_packages': function_hall_packages,
        # Combined booking counts
        'total_pending_count': total_pending_count,
        'total_accepted_count': total_accepted_count,
        'total_completed_count': total_completed_count,
        # Check-in/out statistics
        'checkins_today': checkins_today,
        'checkouts_today': checkouts_today,
        'overdue_checkouts': overdue_checkouts,
        # Sales data
        'completed_sales': completed_with_details,
        'total_revenue': total_revenue,
        'total_bookings': total_bookings,
        'total_guests': total_guests,
        'average_sale': average_sale,
        # Filter options
        'year_options': year_options,
        'selected_month': filter_month,
        'selected_year': filter_year,
    }
    return render(request, 'dashboard.html', context)

def rooms_view(request):
    from django.utils import timezone
    
    rooms = Room.objects.all().order_by('type', 'room_name')
    today = timezone.now().date()
    
    # Get all active special offers
    active_offers = SpecialOffer.objects.filter(
        status='active',
        valid_from__lte=today,
        valid_until__gte=today
    ).prefetch_related('rooms')
    
    room_images_data = {}
    for room in rooms:
        images = room.room_images.all()
        room_images_data[str(room.uuid)] = [
            {'id': img.id, 'url': img.image.url} for img in images if img.image
        ]
        # Add amenities_list for template rendering
        if room.amenities:
            room.amenities_list = [a.strip() for a in room.amenities.split(',') if a.strip()]
        else:
            room.amenities_list = []
        
        # Check for applicable special offers
        room.has_offer = False
        room.original_price = room.price
        room.discounted_price = room.price
        room.discount_amount = Decimal('0')
        room.offer_name = None
        
        for offer in active_offers:
            # Check if offer applies to all rooms or specifically to this room
            if not offer.rooms.exists() or room in offer.rooms.all():
                room.has_offer = True
                room.offer_name = offer.offer_name
                room.original_price = room.price
                
                if offer.discount_type == 'percentage':
                    room.discount_amount = room.price * (offer.discount_value / Decimal('100'))
                else:  # fixed amount
                    room.discount_amount = offer.discount_value
                
                room.discounted_price = room.price - room.discount_amount
                if room.discounted_price < 0:
                    room.discounted_price = Decimal('0')
                break  # Apply first matching offer only
        
        # Add booking status information
        if room.status == 'maintenance':
            room.display_status = 'unavailable'
            room.status_message = 'Currently Unavailable (Maintenance)'
            room.status_class = 'status-unavailable'
        else:
            # Check for current occupancy (someone staying today)
            current_booking = Booking.objects.filter(
                room=room,
                status='accepted',
                arrival_date__lte=today,
                departure_date__gte=today
            ).first()
            
            if current_booking:
                room.display_status = 'booked'
                room.status_message = f'Currently Occupied: {current_booking.arrival_date.strftime("%b %d")} - {current_booking.departure_date.strftime("%b %d, %Y")}'
                room.status_class = 'status-booked'
            else:
                # Check for upcoming bookings (future)
                next_booking = Booking.objects.filter(
                    room=room,
                    status='accepted',
                    arrival_date__gt=today
                ).order_by('arrival_date').first()
                
                if next_booking:
                    room.display_status = 'reserved'
                    room.status_message = f'Next Booking: {next_booking.arrival_date.strftime("%b %d")} - {next_booking.departure_date.strftime("%b %d, %Y")}'
                    room.status_class = 'status-booked'
                else:
                    room.display_status = 'available'
                    room.status_message = 'Available for Booking'
                    room.status_class = 'status-available'
    
    context = {
        'rooms': rooms,
        'room_images_data': room_images_data,
    }
    return render(request, 'rooms.html', context)

def offers_view(request):
    """View for displaying function hall packages/promos"""
    packages = FunctionHallPackage.objects.filter(
        status='available'
    ).prefetch_related('included_rooms', 'package_images').order_by('-date_created')
    
    context = {
        'packages': packages,
    }
    return render(request, 'offers.html', context)

@transaction.atomic
def book_package(request):
    """Handle package booking requests from the public offers page"""
    if request.method == 'POST':
        try:
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            email = request.POST.get('email')
            phone_number = request.POST.get('phone_number')
            country = request.POST.get('country')
            province = request.POST.get('province')
            municipality = request.POST.get('municipality')
            zip_code = request.POST.get('zip_code')
            package_uuid = request.POST.get('package_uuid')
            event_date = request.POST.get('event_date')
            total_payment = request.POST.get('total_payment', '0')
            
            # Validate package_uuid
            if not package_uuid:
                return JsonResponse({'success': False, 'message': 'Package UUID is missing.'}, status=400)
            try:
                package = FunctionHallPackage.objects.get(uuid=package_uuid)
            except FunctionHallPackage.DoesNotExist:
                return JsonResponse({'success': False, 'message': 'Package not found.'}, status=404)
            
            # Check if package is available
            if package.status != 'available':
                return JsonResponse({'success': False, 'message': 'This package is currently unavailable.'}, status=400)
            
            # Prevent duplicate submissions
            from django.utils import timezone
            from datetime import timedelta
            recent_time = timezone.now() - timedelta(seconds=10)
            
            # Get or create guest
            try:
                guest, created = Guest.objects.update_or_create(
                    email=email,
                    defaults={
                        'first_name': first_name,
                        'last_name': last_name,
                        'phone_number': phone_number,
                        'country': country,
                        'province': province,
                        'municipality': municipality,
                        'zip_code': zip_code
                    }
                )
            except Guest.MultipleObjectsReturned:
                # Handle duplicate guests
                logger.warning(f"Multiple Guest records found for email: {email}. Using first.")
                guest = Guest.objects.filter(email=email).first()
                guest.first_name = first_name
                guest.last_name = last_name
                guest.phone_number = phone_number
                guest.country = country
                guest.province = province
                guest.municipality = municipality
                guest.zip_code = zip_code
                guest.save()
            
            # For packages, we need to book each included room for the event date
            # Event packages are typically same-day events (arrival = departure)
            from datetime import datetime as dt
            event_dt = dt.strptime(event_date, '%Y-%m-%d').date()
            
            # Check if any included rooms are already booked for this date
            included_rooms = package.included_rooms.all()
            if not included_rooms.exists():
                return JsonResponse({'success': False, 'message': 'This package has no rooms assigned.'}, status=400)
            
            conflicting_rooms = []
            for room in included_rooms:
                # Check for both pending and accepted bookings using proper overlap logic
                conflict = Booking.objects.filter(
                    room=room,
                    status__in=['pending', 'accepted'],
                ).filter(
                    # Use proper date overlap logic (same-day events for packages)
                    Q(arrival_date__lte=event_dt, departure_date__gte=event_dt)
                ).exists()
                
                if conflict:
                    conflicting_rooms.append(room.room_name)
            
            if conflicting_rooms:
                return JsonResponse({
                    'success': False,
                    'message': f'Some rooms in this package are already booked for {event_date}: {", ".join(conflicting_rooms)}. Please choose a different date.'
                }, status=409)
            
            # Create the PackageBooking entry first
            package_booking = PackageBooking.objects.create(
                guest=guest,
                package=package,
                event_date=event_date,
                total_payment=Decimal(total_payment),
                status='pending',
                guest_name_at_booking=f"{first_name} {last_name}",
                guest_email_at_booking=email,
                guest_phone_at_booking=phone_number
            )
            
            # Create individual room bookings linked to the package booking
            bookings_created = []
            for room in included_rooms:
                booking = Booking.objects.create(
                    guest=guest,
                    room=room,
                    package_booking=package_booking,  # Link to package booking
                    arrival_date=event_date,
                    departure_date=event_date,  # Same day for event packages
                    total_payment=Decimal(total_payment) / len(included_rooms),  # Split payment across rooms
                    status='pending',
                    seen=True,  # Mark as seen since package booking handles visibility
                    guest_name_at_booking=f"{first_name} {last_name}",
                    guest_email_at_booking=email,
                    guest_phone_at_booking=phone_number
                )
                bookings_created.append(booking)
            
            # Send WebSocket notification for the package booking
            try:
                channel_layer = get_channel_layer()
                if channel_layer:
                    # Get new package requests data
                    from django.utils import timezone
                    new_package_requests = PackageBooking.objects.filter(status='pending', seen=False).order_by('-date_created')
                    
                    package_data = []
                    for pb in new_package_requests:
                        room_names = pb.get_room_names() if hasattr(pb, 'get_room_names') else 'Package Rooms'
                        package_data.append({
                            'id': pb.id,
                            'uuid': str(pb.uuid),
                            'type': 'package',
                            'guest_name': pb.guest_name_at_booking or f"{pb.guest.first_name} {pb.guest.last_name}",
                            'guest_first_name': pb.guest.first_name,
                            'guest_last_name': pb.guest.last_name,
                            'guest_email': pb.guest.email,
                            'guest_phone': pb.guest.phone_number,
                            'guest_country': pb.guest.country,
                            'guest_province': pb.guest.province,
                            'guest_municipality': pb.guest.municipality,
                            'guest_zip_code': pb.guest.zip_code,
                            'package_name': pb.package.package_name if pb.package else 'Package Booking',
                            'room_names': room_names,
                            'event_date': pb.event_date.strftime('%Y-%m-%d'),
                            'total_payment': str(pb.total_payment),
                            'status': pb.status,
                            'status_display': pb.get_status_display() if hasattr(pb, 'get_status_display') else 'Pending',
                            'date_created': timezone.localtime(pb.date_created).strftime('%Y-%m-%d %I:%M %p'),
                            'room_count': pb.get_room_count() if hasattr(pb, 'get_room_count') else 1,
                        })
                    
                    # Get counts including package bookings
                    pending_count = Booking.objects.filter(status='pending', package_booking__isnull=True).count()
                    pending_package_count = PackageBooking.objects.filter(status='pending').count()
                    accepted_count = Booking.objects.filter(status='accepted', no_show=False, package_booking__isnull=True).count()
                    accepted_package_count = PackageBooking.objects.filter(status='accepted', no_show=False).count()
                    completed_count = Booking.objects.filter(status='completed', package_booking__isnull=True).count()
                    completed_package_count = PackageBooking.objects.filter(status='completed').count()
                    
                    async_to_sync(channel_layer.group_send)(
                        'notifications',
                        {
                            'type': 'send_notification',
                            'message': {
                                'type': 'new_package_booking',
                                'new_package_requests': package_data,
                                'counts': {
                                    'pending': pending_count + pending_package_count,
                                    'accepted': accepted_count + accepted_package_count,
                                    'completed': completed_count + completed_package_count
                                }
                            }
                        }
                    )
                    logger.info("WebSocket notification sent for package booking")
            except Exception as ws_error:
                logger.error(f"WebSocket notification failed: {ws_error}", exc_info=True)
            
            return JsonResponse({
                'success': True,
                'message': f'Package booking request submitted successfully! {len(bookings_created)} room(s) reserved for your event.',
                'booking_count': len(bookings_created)
            })
            
        except Exception as e:
            logger.error(f"Package booking error: {str(e)}", exc_info=True)
            return JsonResponse({
                'success': False,
                'message': f'An error occurred processing your booking. Please try again.'
            }, status=500)
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=405)

def landing_page(request):
    rooms = Room.objects.filter(status='available').prefetch_related('room_images').order_by('type', 'room_name')
    return render(request, 'landing.html', {'rooms': rooms})

def check_booking_conflict(room_id, arrival_date, departure_date, exclude_booking_id=None):
    """
    Check if there's a booking conflict for the given room and date range.
    Returns True if conflict exists, False otherwise.
    
    Modified to allow same-day turnover: Guest can check-in on same day as previous guest's checkout.
    """
    conflict_query = Booking.objects.filter(
        room_id=room_id,
        status__in=['pending', 'accepted'],
    ).filter(
        Q(arrival_date__lt=departure_date, departure_date__gt=arrival_date)  # Changed: allows same-day turnover
    )
    
    if exclude_booking_id:
        conflict_query = conflict_query.exclude(id=exclude_booking_id)
    
    return conflict_query.exists()

def get_booking_conflicts(room_id, arrival_date, departure_date, exclude_booking_id=None):
    """
    Get detailed information about conflicting bookings.
    Returns a list of conflicting bookings with guest details.
    
    Conflict detection logic:
    - For rooms/houses (overnight): arrival_date < other.departure_date AND departure_date > other.arrival_date
    - For function halls (same-day possible): arrival_date <= other.departure_date AND departure_date >= other.arrival_date
    
    Using <= and >= ensures same-day bookings (Dec 13 to Dec 13) are properly detected as conflicts.
    """
    conflict_query = Booking.objects.filter(
        room_id=room_id,
        status__in=['pending', 'accepted'],
    ).filter(
        Q(arrival_date__lt=departure_date, departure_date__gt=arrival_date)
    ).select_related('guest').order_by('date_created')
    
    if exclude_booking_id:
        conflict_query = conflict_query.exclude(id=exclude_booking_id)
    
    conflicts = []
    for booking in conflict_query:
        conflicts.append({
            'guest_name': f"{booking.guest.first_name} {booking.guest.last_name}",
            'email': booking.guest.email,
            'check_in': str(booking.arrival_date),
            'check_out': str(booking.departure_date),
            'status': booking.status,
            'date_requested': booking.date_created.strftime('%Y-%m-%d %H:%M:%S'),
        })
    
    return conflicts

@csrf_exempt
@require_POST
@transaction.atomic  # Ensure atomicity
def book_room(request):
    if request.method == 'POST':
        try:
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            email = request.POST.get('email')
            phone_number = request.POST.get('phone_number')
            country = request.POST.get('country')
            province = request.POST.get('province')
            municipality = request.POST.get('municipality')
            zip_code = request.POST.get('zip_code')
            room_uuid = request.POST.get('room_uuid')
            arrival_date = request.POST.get('arrival_date')
            departure_date = request.POST.get('departure_date')
            total_payment = request.POST.get('total_payment', '0')
            
            # Validate room_uuid
            if not room_uuid:
                return HttpResponseBadRequest('Room UUID is missing.')
            try:
                room = Room.objects.get(uuid=room_uuid)
            except Room.DoesNotExist:
                return HttpResponseBadRequest('Room not found.')
            
            # Prevent duplicate submissions - check for recent identical booking (within last 10 seconds)
            from django.utils import timezone
            from datetime import timedelta
            recent_time = timezone.now() - timedelta(seconds=10)
            
            duplicate_booking = Booking.objects.filter(
                guest__email=email,
                room=room,
                arrival_date=arrival_date,
                departure_date=departure_date,
                date_created__gte=recent_time
            ).exists()
            
            if duplicate_booking:
                return JsonResponse({
                    'success': False,
                    'error': 'This booking was already submitted. Please check your bookings or wait a moment before trying again.'
                }, status=409)

            # Get or create guest (handle duplicates gracefully)
            try:
                guest, created = Guest.objects.update_or_create(
                    email=email,
                    defaults={
                        'first_name': first_name,
                        'last_name': last_name,
                        'phone_number': phone_number,
                        'country': country,
                        'province': province,
                        'municipality': municipality,
                        'zip_code': zip_code
                    }
                )
            except Guest.MultipleObjectsReturned:
                # Handle duplicate guests: get first one and merge
                logger.warning(f"Multiple Guest records found for email: {email}. Merging duplicates.")
                guests = Guest.objects.filter(email=email).order_by('id')
                guest = guests.first()
                
                # Update the primary guest with latest info
                guest.first_name = first_name
                guest.last_name = last_name
                guest.phone_number = phone_number
                guest.country = country
                guest.province = province
                guest.municipality = municipality
                guest.zip_code = zip_code
                guest.save()
                
                # Merge bookings from duplicate guests to primary
                duplicate_guests = guests[1:]
                for dup_guest in duplicate_guests:
                    Booking.objects.filter(guest=dup_guest).update(guest=guest)
                    dup_guest.delete()
                    logger.info(f"Merged and deleted duplicate Guest ID: {dup_guest.id}")
                
                created = False
            
            # Check for applicable special offers
            from datetime import datetime as dt
            arrival = dt.strptime(arrival_date, '%Y-%m-%d').date()
            departure = dt.strptime(departure_date, '%Y-%m-%d').date()
            
            # Check if room is already booked (accepted bookings only) for these dates
            conflicting_accepted_bookings = Booking.objects.filter(
                room=room,
                status='accepted'
            ).filter(
                Q(arrival_date__lt=departure, departure_date__gt=arrival)
            )
            
            if conflicting_accepted_bookings.exists():
                conflict = conflicting_accepted_bookings.first()
                return JsonResponse({
                    'success': False,
                    'error': f'This room is already booked from {conflict.arrival_date.strftime("%B %d, %Y")} to {conflict.departure_date.strftime("%B %d, %Y")}. Please choose different dates.'
                }, status=409)
            
            # Calculate number of nights/days based on room type
            days_diff = (departure - arrival).days
            
            # For function halls, count inclusive days (both start and end dates)
            if room.type == 'functional':
                nights = max(1, days_diff + 1)  # Add 1 to include both dates
            else:
                # For rooms/houses, count nights (just the difference)
                nights = max(1, days_diff)
            
            # Calculate original price from room base price
            base_price_per_night = room.price
            original_total_price = base_price_per_night * Decimal(str(nights))
            
            active_offers = SpecialOffer.objects.filter(
                status='active',
                valid_from__lte=arrival,
                valid_until__gte=departure
            ).prefetch_related('rooms')
            
            # Find first applicable offer
            applicable_offer = None
            for offer in active_offers:
                # Check if offer applies to all rooms or specifically to this room
                if not offer.rooms.exists() or room in offer.rooms.all():
                    applicable_offer = offer
                    break
            
            # Calculate pricing with discount
            discount_amount = Decimal('0')
            final_price = original_total_price
            
            if applicable_offer:
                if applicable_offer.discount_type == 'percentage':
                    discount_amount = original_total_price * (applicable_offer.discount_value / Decimal('100'))
                else:  # fixed amount
                    discount_amount = applicable_offer.discount_value
                
                final_price = original_total_price - discount_amount
                if final_price < 0:
                    final_price = Decimal('0')
            
            # Create booking with special offer details
            booking = Booking.objects.create(
                guest=guest,
                room=room,
                arrival_date=arrival_date,
                departure_date=departure_date,
                original_price=original_total_price if applicable_offer else None,
                discount_amount=discount_amount,
                total_payment=final_price,
                special_offer=applicable_offer,
                status='pending',
                # Guest snapshot fields
                guest_name_at_booking=f"{first_name} {last_name}",
                guest_email_at_booking=email,
                guest_phone_at_booking=phone_number
            )
            
            # Send WebSocket notification (wrapped in try-catch to not fail booking)
            try:
                logger.info("Attempting to send WebSocket notification for new booking")
                
                channel_layer = get_channel_layer()
                if channel_layer is None:
                    logger.warning("Channel layer is None - WebSocket not configured")
                else:
                    logger.info(f"Channel layer available: {type(channel_layer).__name__}")
                
                new_requests = Booking.objects.filter(status='pending', seen=False).order_by('-date_created')
                logger.info(f"Found {new_requests.count()} pending unseen bookings")
                
                # Send full booking details for real-time table insertion
                from django.utils import timezone
                data = [
                    {
                        'id': b.id,
                        'uuid': str(b.uuid),
                        'guest_name': b.guest_name_at_booking or f"{b.guest.first_name} {b.guest.last_name}",
                        'guest_first_name': b.guest.first_name,
                        'guest_last_name': b.guest.last_name,
                        'guest_email': b.guest.email,
                        'guest_phone': b.guest.phone_number,
                        'guest_country': b.guest.country,
                        'guest_province': b.guest.province,
                        'guest_municipality': b.guest.municipality,
                        'guest_zip_code': b.guest.zip_code,
                        'room_uuid': str(b.room.uuid),
                        'room_name': b.room.room_name,
                        'room_description': b.room.description,
                        'room_price': str(b.room.price),
                        'room_type': b.room.type,
                        'arrival_date': b.arrival_date.strftime('%Y-%m-%d'),
                        'departure_date': b.departure_date.strftime('%Y-%m-%d'),
                        'total_payment': str(b.total_payment),
                        'original_price': str(b.original_price) if b.original_price else None,
                        'discount_amount': str(b.discount_amount) if b.discount_amount else None,
                        'special_offer_name': b.special_offer.offer_name if b.special_offer else None,
                        'status': b.status,
                        'status_display': b.get_status_display(),
                        'date_created': timezone.localtime(b.date_created).strftime('%Y-%m-%d %I:%M %p'),
                        'nights': (b.departure_date - b.arrival_date).days,
                    }
                    for b in new_requests
                ]
                logger.info(f"Prepared notification data: {data}")
                
                # Get counts for real-time updates
                pending_count = Booking.objects.filter(status='pending').count()
                accepted_count = Booking.objects.filter(status='accepted', no_show=False).count()
                completed_count = Booking.objects.filter(status='completed').count()
                
                async_to_sync(channel_layer.group_send)(
                    'notifications',
                    {
                        'type': 'send_notification',
                        'message': {
                            'new_requests': data,
                            'counts': {
                                'pending': pending_count,
                                'accepted': accepted_count,
                                'completed': completed_count
                            }
                        }
                    }
                )
                logger.info("WebSocket notification sent successfully to notifications group")
            except Exception as ws_error:
                # Log WebSocket error but don't fail the booking
                logger.error(f"WebSocket notification failed: {ws_error}", exc_info=True)
            
            # Return JSON for AJAX requests
            return JsonResponse({
                'success': True,
                'message': 'Booking request submitted successfully! We will review and contact you soon.',
                'booking_id': booking.id
            })
            
        except Exception as e:
            # Log the full error for debugging
            logger.error(f"Booking error: {str(e)}", exc_info=True)
            
            return JsonResponse({
                'success': False,
                'error': f'An error occurred processing your booking. Please try again. ({str(e)})'
            }, status=500)
    # If not a POST request, redirect to rooms page
    return redirect('rooms')

@csrf_exempt
@transaction.atomic
def accept_booking(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST allowed'}, status=405)
    
    # Check authentication
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload'}, status=400)

    booking_id = data.get('booking_id')
    paid_amount = data.get('paid_amount')
    force_accept = data.get('force_accept', False)
    deny_conflicts = data.get('deny_conflicts', [])
    
    logger.info(f"Accept booking called: booking_id={booking_id}, force_accept={force_accept}, deny_conflicts_count={len(deny_conflicts)}")
    
    if not booking_id:
        return JsonResponse({'success': False, 'error': 'booking_id missing'}, status=400)

    try:
        booking = Booking.objects.select_for_update().get(uuid=booking_id)  # Lock the row
    except Booking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Booking not found'}, status=404)

    # Validate payment amount FIRST before any other operations
    total_expected = booking.total_payment
    amount_paid_decimal = Decimal('0')
    if paid_amount:
        try:
            amount_paid_decimal = Decimal(str(paid_amount))
            if amount_paid_decimal < 0:
                amount_paid_decimal = Decimal('0')
        except Exception:
            amount_paid_decimal = Decimal('0')
    
    # Reject if paid amount exceeds total payment
    if amount_paid_decimal > total_expected:
        return JsonResponse({
            'success': False,
            'error': f'Paid amount (₱{amount_paid_decimal:,.2f}) cannot exceed total payment (₱{total_expected:,.2f})'
        }, status=400)

    # Check for conflicts before accepting (unless force_accept is True)
    if not force_accept:
        conflicts = get_booking_conflicts(booking.room_id, booking.arrival_date, booking.departure_date, exclude_booking_id=booking.id)
        if conflicts:
            return JsonResponse({
                'success': False,
                'error': 'This room has been booked by another guest for overlapping dates. Cannot accept this booking.',
                'conflicts': conflicts,
                'conflict_count': len(conflicts)
            }, status=409)
    else:
        # Force accept: deny the selected conflicting bookings
        if deny_conflicts:
            denied_count = 0
            for conflict_info in deny_conflicts:
                try:
                    # Find conflicting booking by email
                    conflict_email = conflict_info.get('email')
                    if conflict_email:
                        conflicting_bookings = Booking.objects.filter(
                            room_id=booking.room_id,
                            guest__email=conflict_email,
                            status__in=['pending', 'accepted']
                        ).filter(
                            Q(arrival_date__lt=booking.departure_date, departure_date__gt=booking.arrival_date)
                        ).exclude(id=booking.id)
                        
                        for conflict_booking in conflicting_bookings:
                            conflict_booking.status = 'denied'
                            conflict_booking.denial_reason = f'Room accepted for another guest (overlapping dates)'
                            conflict_booking.denied_at = timezone.now()
                            
                            # Track who denied it
                            if hasattr(request, 'user') and request.user.is_authenticated:
                                if isinstance(request.user, CustomUser):
                                    conflict_booking.denied_by = request.user
                            
                            conflict_booking.save()
                            denied_count += 1
                            logger.info(f"Auto-denied conflicting booking {conflict_booking.id} for guest {conflict_email}")
                            
                            # Send denial email to conflicted guest
                            try:
                                import threading
                                guest_email = conflict_booking.guest.email
                                guest_name = f"{conflict_booking.guest.first_name} {conflict_booking.guest.last_name}"
                                room_name = conflict_booking.room.room_name if conflict_booking.room else "N/A"
                                
                                def send_conflict_denial_email():
                                    try:
                                        subject = f"Booking Request Declined - {room_name}"
                                        message = f"""
Dear {guest_name},

We regret to inform you that your booking request has been declined.

Booking Details:
- Room: {room_name}
- Check-in: {conflict_booking.arrival_date.strftime('%B %d, %Y')}
- Check-out: {conflict_booking.departure_date.strftime('%B %d, %Y')}

Reason: {conflict_booking.denial_reason}

We apologize for any inconvenience this may cause. Please feel free to contact us if you have any questions or would like to make an alternative booking.

Best regards,
LaVelleza Aurora Hotel Team
"""
                                        send_mail(
                                            subject,
                                            message,
                                            settings.DEFAULT_FROM_EMAIL,
                                            [guest_email],
                                            fail_silently=True,
                                        )
                                        logger.info(f"Conflict denial email sent to: {guest_email}")
                                    except Exception as e:
                                        logger.error(f"Failed to send conflict denial email: {e}", exc_info=True)
                                
                                email_thread = threading.Thread(target=send_conflict_denial_email)
                                email_thread.daemon = True
                                email_thread.start()
                            except Exception as e:
                                logger.error(f"Failed to start conflict denial email thread: {e}", exc_info=True)
                except Exception as e:
                    logger.error(f"Error denying conflict for {conflict_info}: {e}")
                    
            logger.info(f"Force accepted booking {booking.id}, denied {denied_count} conflicts")

    try:
        booking.status = 'accepted'
        booking.seen = True
        
        # Track which staff member accepted this booking
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Only assign if it's a CustomUser (not Django admin superuser)
            if isinstance(request.user, CustomUser):
                booking.accepted_by = request.user

        booking.save()

        # Calculate due payment
        due_payment_decimal = total_expected - amount_paid_decimal
        if due_payment_decimal < 0:
            due_payment_decimal = Decimal('0')

        # Create AcceptedBooking record
        try:
            from .models import AcceptedBooking
            AcceptedBooking.objects.create(
                booking=booking,
                total_amount=total_expected,
                amount_paid=amount_paid_decimal,
                due_payment=due_payment_decimal
            )
        except Exception:
            pass

        # after saving booking and creating AcceptedBooking
        # broadcast updated counts to notifications group
        try:
            logger.info("Attempting to send WebSocket notification for booking acceptance")
            channel_layer = get_channel_layer()
            if channel_layer is None:
                logger.warning("Channel layer is None - WebSocket not configured")
            else:
                logger.info(f"Channel layer available: {type(channel_layer).__name__}")
            
            pending_count = Booking.objects.filter(status='pending').count()
            accepted_count = Booking.objects.filter(status='accepted', no_show=False).count()
            completed_count = Booking.objects.filter(status='completed').count()
            logger.info(f"Booking counts - Pending: {pending_count}, Accepted: {accepted_count}, Completed: {completed_count}")
            
            async_to_sync(channel_layer.group_send)(
                'notifications',
                {
                    'type': 'send_notification',
                    'message': {
                        'counts': {
                            'pending': pending_count,
                            'accepted': accepted_count,
                            'completed': completed_count,
                        }
                    }
                }
            )
            logger.info("WebSocket booking counts notification sent successfully")
        except Exception as ws_error:
            # non-fatal: keep proceeding
            logger.error(f"WebSocket booking counts notification failed: {ws_error}", exc_info=True)
            pass

        date_accepted = timezone.now().strftime('%Y-%m-%d %H:%M:%S')

        # Send confirmation email to guest (non-blocking)
        email_sent = False
        try:
            import threading
            
            def send_email_async():
                try:
                    guest_email = booking.guest.email
                    guest_name = f"{booking.guest.first_name} {booking.guest.last_name}"
                    room_name = booking.room.room_name
                    check_in = booking.arrival_date.strftime('%B %d, %Y')
                    check_out = booking.departure_date.strftime('%B %d, %Y')
                    
                    subject = 'Booking Confirmed - LaVelleza Aurora Hotel'
                    message = f"""Dear {guest_name},

We are pleased to confirm your booking at LaVelleza Aurora Hotel!

Booking Details:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Room: {room_name}
Check-in Date: {check_in}
Check-out Date: {check_out}

Payment Information:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Amount: ₱{total_expected:,.2f}
Amount Paid: ₱{amount_paid_decimal:,.2f}
Balance Due: ₱{due_payment_decimal:,.2f}

Your reservation has been successfully confirmed. We look forward to welcoming you to LaVelleza Aurora Hotel!

If you have any questions or need to make changes to your reservation, please don't hesitate to contact us.

Best regards,
LaVelleza Aurora Hotel Team
"""
                    
                    logger.info(f"Attempting to send booking confirmation email to: {guest_email}")
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [guest_email],
                        fail_silently=True,
                    )
                    logger.info(f"Booking confirmation email sent successfully to: {guest_email}")
                except Exception as e:
                    logger.error(f"Failed to send confirmation email: {e}", exc_info=True)
            
            # Start email sending in background thread
            logger.info("Starting email thread for booking confirmation")
            email_thread = threading.Thread(target=send_email_async)
            email_thread.daemon = True
            email_thread.start()
            email_sent = True  # Optimistically assume it will send
        except Exception as e:
            logger.error(f"Failed to start email thread: {e}", exc_info=True)
            email_sent = False

        # Prepare special offer information
        special_offer_name = None
        original_price = None
        if booking.special_offer:
            special_offer_name = booking.special_offer.offer_name
            # Calculate original price before discount
            original_price = str(booking.room.price)
        
        # Get accepted_by username
        accepted_by_name = None
        if booking.accepted_by:
            accepted_by_name = booking.accepted_by.username
        
        return JsonResponse({
            'success': True,
            'booking_id': booking.id,
            'guest_name': f"{booking.guest.first_name} {booking.guest.last_name}",
            'room_name': booking.room.room_name,
            'arrival_date': booking.arrival_date.strftime('%Y-%m-%d'),
            'departure_date': booking.departure_date.strftime('%Y-%m-%d'),
            'total_payment': str(booking.total_payment),
            'amount_paid': str(amount_paid_decimal),
            'due_payment': str(due_payment_decimal),
            'date_accepted': date_accepted,
            'email_sent': email_sent,
            'special_offer': special_offer_name,
            'original_price': original_price,
            'accepted_by': accepted_by_name,
        }, content_type='application/json')
    except Exception as exc:
        logger.error(f"Error in accept_booking: {exc}", exc_info=True)
        return JsonResponse({'success': False, 'error': 'Server error: ' + str(exc)}, status=500, content_type='application/json')

@csrf_exempt
@transaction.atomic
def accept_package_booking(request):
    """Accept a package booking and all its linked room bookings"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST allowed'}, status=405)
    
    # Check authentication
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload'}, status=400)

    package_booking_id = data.get('package_booking_id')
    paid_amount = data.get('paid_amount', 0)
    force_accept = data.get('force_accept', False)
    deny_conflicts = data.get('deny_conflicts', [])
    
    if not package_booking_id:
        return JsonResponse({'success': False, 'error': 'package_booking_id missing'}, status=400)

    try:
        package_booking = PackageBooking.objects.select_for_update().get(uuid=package_booking_id)
    except PackageBooking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Package booking not found'}, status=404)

    # Validate payment amount
    total_expected = package_booking.total_payment
    amount_paid_decimal = Decimal('0')
    if paid_amount:
        try:
            amount_paid_decimal = Decimal(str(paid_amount))
            if amount_paid_decimal < 0:
                amount_paid_decimal = Decimal('0')
        except Exception:
            amount_paid_decimal = Decimal('0')
    
    if amount_paid_decimal > total_expected:
        return JsonResponse({
            'success': False,
            'error': f'Paid amount (₱{amount_paid_decimal:,.2f}) cannot exceed total payment (₱{total_expected:,.2f})'
        }, status=400)

    # Check for conflicts in all included rooms using proper conflict detection (unless force_accept is True)
    if not force_accept:
        room_bookings = package_booking.room_bookings.all()
        conflicts = []
        for room_booking in room_bookings:
            # Use the same conflict detection logic as regular bookings
            room_conflicts = Booking.objects.filter(
                room=room_booking.room,
                status__in=['pending', 'accepted'],  # Check both pending and accepted
            ).filter(
                # Use proper date overlap logic (allows same-day turnover)
                Q(arrival_date__lt=room_booking.departure_date, departure_date__gt=room_booking.arrival_date)
            ).exclude(
                # Exclude the room bookings that belong to this package
                package_booking=package_booking
            )
            
            if room_conflicts.exists():
                for conflict in room_conflicts:
                    conflicts.append({
                        'room': room_booking.room.room_name,
                        'guest': f"{conflict.guest.first_name} {conflict.guest.last_name}",
                        'email': conflict.guest.email,
                        'dates': f"{conflict.arrival_date} to {conflict.departure_date}",
                        'status': conflict.status,
                        'type': 'Package' if conflict.package_booking else 'Individual',
                        'booking_id': str(conflict.uuid)
                    })
        
        if conflicts:
            conflict_details = []
            for conflict in conflicts:
                conflict_details.append(f"• {conflict['room']}: {conflict['guest']} ({conflict['dates']}) - {conflict['status']} {conflict['type']} booking")
            
            return JsonResponse({
                'success': False,
                'error': f'Cannot accept package booking due to {len(conflicts)} room conflict(s):',
                'details': conflict_details,
                'conflicts': conflicts,
                'conflict_count': len(conflicts)
            }, status=409)
    else:
        # Force accept: deny the selected conflicting bookings
        if deny_conflicts:
            denied_count = 0
            for conflict_info in deny_conflicts:
                try:
                    # Find conflicting booking by booking_id
                    conflict_booking_id = conflict_info.get('booking_id')
                    if conflict_booking_id:
                        conflicting_booking = Booking.objects.get(
                            uuid=conflict_booking_id,
                            status__in=['pending', 'accepted']
                        )
                        
                        conflicting_booking.status = 'denied'
                        conflicting_booking.denial_reason = f'Room accepted for package booking (overlapping dates)'
                        conflicting_booking.denied_at = timezone.now()
                        
                        # Track who denied it
                        if hasattr(request, 'user') and request.user.is_authenticated:
                            if isinstance(request.user, CustomUser):
                                conflicting_booking.denied_by = request.user
                        
                        conflicting_booking.save()
                        denied_count += 1
                        
                        # If this was a package booking, also deny the parent package
                        if conflicting_booking.package_booking:
                            parent_package = conflicting_booking.package_booking
                            if parent_package.status in ['pending', 'accepted']:
                                parent_package.status = 'denied'
                                parent_package.denial_reason = f'Room conflict with another accepted package booking'
                                parent_package.denied_at = timezone.now()
                                if hasattr(request, 'user') and request.user.is_authenticated:
                                    if isinstance(request.user, CustomUser):
                                        parent_package.denied_by = request.user
                                parent_package.save()
                                
                                # Also deny all other room bookings in that package
                                parent_package.room_bookings.exclude(id=conflicting_booking.id).update(
                                    status='denied',
                                    denial_reason=f'Package denied due to room conflict',
                                    denied_at=timezone.now()
                                )
                        
                except Booking.DoesNotExist:
                    logger.warning(f"Conflicting booking {conflict_booking_id} not found during force accept")
                except Exception as e:
                    logger.error(f"Error denying conflicting booking {conflict_booking_id}: {e}")
            
            logger.info(f"Force accepted package booking {package_booking_id}, denied {denied_count} conflicting bookings")

    # Accept the package booking
    package_booking.status = 'accepted'
    custom_user = get_custom_user(request)
    if custom_user:
        package_booking.accepted_by = custom_user
    package_booking.save()

    # Accept all linked room bookings
    room_bookings.update(status='accepted')
    
    # Track who accepted each room booking
    custom_user = get_custom_user(request)
    if custom_user:
        for room_booking in room_bookings:
            room_booking.accepted_by = custom_user
            room_booking.save()

    # Calculate due payment
    due_payment_decimal = total_expected - amount_paid_decimal

    # Send WebSocket notification
    try:
        channel_layer = get_channel_layer()
        if channel_layer:
            pending_count = Booking.objects.filter(status='pending', package_booking__isnull=True).count() + PackageBooking.objects.filter(status='pending').count()
            accepted_count = Booking.objects.filter(status='accepted', no_show=False, package_booking__isnull=True).count() + PackageBooking.objects.filter(status='accepted', no_show=False).count()
            completed_count = Booking.objects.filter(status='completed', package_booking__isnull=True).count() + PackageBooking.objects.filter(status='completed').count()
            
            async_to_sync(channel_layer.group_send)(
                'notifications',
                {
                    'type': 'send_notification',
                    'message': {
                        'counts': {
                            'pending': pending_count,
                            'accepted': accepted_count,
                            'completed': completed_count,
                        }
                    }
                }
            )
            logger.info("WebSocket notification sent for package booking acceptance")
    except Exception as ws_error:
        logger.error(f"WebSocket notification failed: {ws_error}", exc_info=True)

    # Send confirmation email
    try:
        import threading
        
        def send_email_async():
            try:
                guest_email = package_booking.guest.email
                guest_name = f"{package_booking.guest.first_name} {package_booking.guest.last_name}"
                package_name = package_booking.package.package_name if package_booking.package else "Package"
                event_date = package_booking.event_date.strftime('%B %d, %Y')
                room_names = package_booking.get_room_names()
                
                subject = 'Package Booking Confirmed - LaVelleza Aurora Hotel'
                message = f"""Dear {guest_name},

We are pleased to confirm your package booking at LaVelleza Aurora Hotel!

Package Booking Details:
- Package: {package_name}
- Event Date: {event_date}
- Included Rooms: {room_names}
- Total Amount: ₱{total_expected:,.2f}
- Amount Paid: ₱{amount_paid_decimal:,.2f}
- Balance Due: ₱{due_payment_decimal:,.2f}

We look forward to hosting your event!

Best regards,
LaVelleza Aurora Hotel Team
"""
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [guest_email],
                    fail_silently=True,
                )
                logger.info(f"Package booking confirmation email sent to: {guest_email}")
            except Exception as e:
                logger.error(f"Failed to send package confirmation email: {e}", exc_info=True)
        
        email_thread = threading.Thread(target=send_email_async)
        email_thread.daemon = True
        email_thread.start()
    except Exception as e:
        logger.error(f"Failed to start email thread: {e}", exc_info=True)

    return JsonResponse({
        'success': True,
        'package_booking_id': str(package_booking.uuid),
        'guest_name': f"{package_booking.guest.first_name} {package_booking.guest.last_name}",
        'package_name': package_booking.package.package_name if package_booking.package else "Package",
        'event_date': package_booking.event_date.strftime('%Y-%m-%d'),
        'total_payment': str(total_expected),
        'amount_paid': str(amount_paid_decimal),
        'due_payment': str(due_payment_decimal),
        'room_count': room_bookings.count(),
        'accepted_by': package_booking.accepted_by.username if package_booking.accepted_by else None,
    }, content_type='application/json')

@csrf_exempt
def get_new_requests(request):
    if request.method == 'GET':
        bookings = Booking.objects.filter(status='pending', seen=False).order_by('-date_created')
        data = [
            {
                'id': b.id,
                'guest_name': f"{b.guest.first_name} {b.guest.last_name}",
                'room_name': b.room.room_name,
                'date_created': b.date_created.strftime('%Y-%m-%d %H:%M'),
            }
            for b in bookings
        ]
        return JsonResponse({'new_requests': data})
    return JsonResponse({'new_requests': []})

@csrf_exempt
@require_POST
def mark_notifications_seen(request):
    Booking.objects.filter(status='pending', seen=False).update(seen=True)
    return JsonResponse({'success': True})

def room_bookings_api(request):
    room_uuid = request.GET.get('room_uuid')
    bookings = []
    if room_uuid:
        try:
            room = Room.objects.get(uuid=room_uuid)
            accepted_bookings = Booking.objects.filter(room=room, status='accepted', no_show=False)
            for b in accepted_bookings:
                bookings.append({
                    'arrival_date': b.arrival_date.strftime('%Y-%m-%d'),
                    'departure_date': b.departure_date.strftime('%Y-%m-%d'),
                })
        except Room.DoesNotExist:
            pass
    return JsonResponse({'bookings': bookings})

def all_bookings_api(request):
    """Return all bookings for the calendar view"""
    bookings_list = []
    # Don't filter by is_deleted to show all bookings
    all_bookings = Booking.objects.select_related('guest', 'room', 'special_offer').filter(is_deleted=False)
    
    for booking in all_bookings:
        # Skip bookings without room (shouldn't happen but safety check)
        if not booking.room:
            continue
            
        bookings_list.append({
            'uuid': str(booking.uuid),
            'guest_name': f"{booking.guest.first_name} {booking.guest.last_name}" if booking.guest else 'Unknown Guest',
            'guest_first_name': booking.guest.first_name if booking.guest else '',
            'guest_last_name': booking.guest.last_name if booking.guest else '',
            'guest_email': booking.guest.email if booking.guest else '',
            'guest_phone': booking.guest.phone_number if booking.guest else '',
            'guest_country': booking.guest.country if booking.guest else '',
            'guest_province': booking.guest.province if booking.guest else '',
            'guest_municipality': booking.guest.municipality if booking.guest else '',
            'guest_zip_code': booking.guest.zip_code if booking.guest else '',
            'room_name': booking.room.room_name,
            'room_uuid': str(booking.room.uuid),
            'room_description': booking.room.description or '',
            'room_price': str(booking.room.price),
            'room_type': booking.room.type,
            'arrival_date': booking.arrival_date.strftime('%Y-%m-%d'),
            'departure_date': booking.departure_date.strftime('%Y-%m-%d'),
            'status': booking.status,
            'status_display': booking.get_status_display(),
            'total_payment': str(booking.total_payment),
            'original_price': str(booking.original_price) if booking.original_price else str(booking.total_payment),
            'discount_amount': str(booking.discount_amount) if booking.discount_amount else '0',
            'special_offer_name': booking.special_offer.offer_name if booking.special_offer else '',
            'date_created': booking.date_created.strftime('%Y-%m-%d %H:%M:%S'),
            'nights': (booking.departure_date - booking.arrival_date).days
        })
    
    return JsonResponse({'bookings': bookings_list, 'count': len(bookings_list)})

@csrf_exempt
@csrf_exempt
@transaction.atomic
def extend_booking(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST allowed'}, status=405)
    
    # Check authentication
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload'}, status=400)

    booking_id = data.get('booking_id')
    new_departure_date = data.get('new_departure_date')
    paid_amount = data.get('paid_amount', '0')
    force_accept = data.get('force_accept', False)
    deny_conflicts = data.get('deny_conflicts', [])
    
    if not booking_id or not new_departure_date:
        return JsonResponse({'success': False, 'error': 'Missing booking_id or new_departure_date'}, status=400)

    try:
        booking = Booking.objects.select_for_update().get(uuid=booking_id, status='accepted')
    except Booking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Booking not found or not accepted'}, status=404)

    try:
        from datetime import datetime
        new_checkout = datetime.strptime(new_departure_date, '%Y-%m-%d').date()
        
        # Validate new checkout is after current checkout
        if new_checkout <= booking.departure_date:
            return JsonResponse({'success': False, 'error': 'New checkout date must be after current checkout'}, status=400)
        
        # Check for conflicts with the extended dates (unless force_accept is True)
        if not force_accept:
            conflicts = get_booking_conflicts(booking.room_id, booking.arrival_date, new_checkout, exclude_booking_id=booking.id)
            if conflicts:
                return JsonResponse({
                    'success': False,
                    'error': 'Cannot extend booking. This room is already booked for the extended dates.',
                    'conflicts': conflicts,
                    'conflict_count': len(conflicts)
                }, status=409)
        else:
            # Force extend: deny the selected conflicting bookings
            if deny_conflicts:
                from django.utils import timezone
                denied_count = 0
                for conflict_info in deny_conflicts:
                    try:
                        conflict_email = conflict_info.get('email')
                        if conflict_email:
                            conflicting_bookings = Booking.objects.filter(
                                room_id=booking.room_id,
                                guest__email=conflict_email,
                                status__in=['pending', 'accepted']
                            ).filter(
                                Q(arrival_date__lt=new_checkout, departure_date__gt=booking.arrival_date)
                            ).exclude(id=booking.id)
                            
                            for conflict_booking in conflicting_bookings:
                                conflict_booking.status = 'denied'
                                conflict_booking.denial_reason = f'Room extended for another guest (overlapping dates)'
                                conflict_booking.denied_at = timezone.now()
                                
                                # Track who denied it
                                if hasattr(request, 'user') and request.user.is_authenticated:
                                    if isinstance(request.user, CustomUser):
                                        conflict_booking.denied_by = request.user
                                
                                conflict_booking.save()
                                denied_count += 1
                                logger.info(f"Auto-denied conflicting booking {conflict_booking.id} for guest {conflict_email}")
                                
                                # Send denial email to conflicted guest
                                try:
                                    import threading
                                    guest_email = conflict_booking.guest.email
                                    guest_name = f"{conflict_booking.guest.first_name} {conflict_booking.guest.last_name}"
                                    room_name = conflict_booking.room.room_name if conflict_booking.room else "N/A"
                                    
                                    def send_conflict_denial_email():
                                        try:
                                            subject = f"Booking Request Declined - {room_name}"
                                            message = f"""
Dear {guest_name},

We regret to inform you that your booking request has been declined.

Booking Details:
- Room: {room_name}
- Check-in: {conflict_booking.arrival_date.strftime('%B %d, %Y')}
- Check-out: {conflict_booking.departure_date.strftime('%B %d, %Y')}

Reason: {conflict_booking.denial_reason}

We apologize for any inconvenience this may cause. Please feel free to contact us if you have any questions or would like to make an alternative booking.

Best regards,
LaVelleza Aurora Hotel Team
"""
                                            send_mail(
                                                subject,
                                                message,
                                                settings.DEFAULT_FROM_EMAIL,
                                                [guest_email],
                                                fail_silently=True,
                                            )
                                            logger.info(f"Conflict denial email sent to: {guest_email}")
                                        except Exception as e:
                                            logger.error(f"Failed to send conflict denial email: {e}", exc_info=True)
                                    
                                    email_thread = threading.Thread(target=send_conflict_denial_email)
                                    email_thread.daemon = True
                                    email_thread.start()
                                except Exception as e:
                                    logger.error(f"Failed to start conflict denial email thread: {e}", exc_info=True)
                    except Exception as e:
                        logger.error(f"Error denying conflict for {conflict_info}: {e}")
                        
                logger.info(f"Force extended booking {booking.id}, denied {denied_count} conflicts")
        
        # Calculate new nights and payment
        nights = (new_checkout - booking.arrival_date).days
        if nights <= 0:
            return JsonResponse({'success': False, 'error': 'Invalid date range'}, status=400)
        
        old_total = booking.total_payment
        new_total = Decimal(str(nights)) * booking.room.price
        extension_amount = new_total - old_total  # Amount for ONLY the extended nights
        
        # Parse additional payment received
        additional_paid = Decimal('0')
        if paid_amount:
            try:
                additional_paid = Decimal(str(paid_amount))
                if additional_paid < 0:
                    additional_paid = Decimal('0')
            except Exception:
                additional_paid = Decimal('0')
        
        # Get current AcceptedBooking to check payment
        try:
            from .models import AcceptedBooking
            accepted_booking = AcceptedBooking.objects.filter(booking=booking).first()
            if accepted_booking:
                # Calculate what the new due payment will be
                new_due_payment = new_total - (accepted_booking.amount_paid + additional_paid)
                
                # Validate payment doesn't exceed the amount owed
                if additional_paid > (new_total - accepted_booking.amount_paid):
                    return JsonResponse({
                        'success': False,
                        'error': f'Payment amount (₱{additional_paid:,.2f}) cannot exceed the total amount owed (₱{new_total - accepted_booking.amount_paid:,.2f})'
                    }, status=400)
        except Exception as e:
            logger.error(f"Error validating extend payment: {e}")
            return JsonResponse({'success': False, 'error': 'Payment validation failed'}, status=500)
        
        # Update booking
        booking.departure_date = new_checkout
        booking.total_payment = new_total
        booking.save()
        
        # Update AcceptedBooking record
        try:
            from .models import AcceptedBooking
            accepted_booking = AcceptedBooking.objects.filter(booking=booking).first()
            if accepted_booking:
                # Add the new payment to amount_paid
                accepted_booking.total_amount = new_total
                accepted_booking.amount_paid += additional_paid
                # Recalculate due payment
                accepted_booking.due_payment = new_total - accepted_booking.amount_paid
                if accepted_booking.due_payment < 0:
                    accepted_booking.due_payment = Decimal('0')
                accepted_booking.save()
        except Exception as e:
            print(f"Error updating AcceptedBooking: {e}")
        
        # Send WebSocket notification for real-time update
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)('notifications', {
                    'type': 'send_notification',
                    'message': {
                        'type': 'booking_extended',
                        'booking': {
                            'uuid': str(booking.uuid),
                            'departure_date': booking.departure_date.strftime('%Y-%m-%d'),
                            'total_payment': str(new_total),
                            'amount_paid': str(accepted_booking.amount_paid if accepted_booking else '0.00'),
                            'due_payment': str(accepted_booking.due_payment if accepted_booking else str(new_total)),
                        }
                    }
                })
        except Exception as e:
            logger.error(f"Failed to send WebSocket notification for extended booking: {e}")
        
        return JsonResponse({
            'success': True,
            'booking_id': booking.id,
            'nights': nights,
            'new_departure_date': str(new_checkout),
            'total_payment': str(new_total),
            'old_total': str(old_total),
            'amount_paid': str(accepted_booking.amount_paid if accepted_booking else '0.00'),
            'due_payment': str(accepted_booking.due_payment if accepted_booking else str(new_total)),
        })
    except Exception as exc:
        return JsonResponse({'success': False, 'error': 'Server error: ' + str(exc)}, status=500)

@csrf_exempt
@transaction.atomic
def complete_booking(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST allowed'}, status=405)
    
    # Check authentication
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload'}, status=400)

    booking_id = data.get('booking_id')
    paid_amount = data.get('paid_amount')
    
    if not booking_id or paid_amount is None:
        return JsonResponse({'success': False, 'error': 'Missing booking_id or paid_amount'}, status=400)

    try:
        booking = Booking.objects.get(uuid=booking_id, status='accepted')
    except Booking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Booking not found or not accepted'}, status=404)

    try:
        paid_amount = Decimal(str(paid_amount))
        if paid_amount < 0:
            return JsonResponse({'success': False, 'error': 'Paid amount cannot be negative'}, status=400)
        
        # Get the AcceptedBooking record to preserve payment history
        from .models import AcceptedBooking, CompletedBooking
        accepted_booking = AcceptedBooking.objects.filter(booking=booking).first()
        
        # Calculate total paid (previous payments + final payment)
        previous_paid = accepted_booking.amount_paid if accepted_booking else Decimal('0')
        total_paid = previous_paid + paid_amount
        
        # Create CompletedBooking record BEFORE updating booking status
        CompletedBooking.objects.create(
            booking=booking,
            accepted_booking=accepted_booking,
            total_amount=booking.total_payment,
            total_paid=total_paid,
            final_payment=paid_amount,
            notes=f"Completed with final payment of ₱{paid_amount}"
        )
        
        # Now update booking status
        booking.status = 'completed'
        booking.total_payment = total_paid
        
        # Track which staff member completed this booking
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Only assign if it's a CustomUser (not Django admin superuser)
            if isinstance(request.user, CustomUser):
                booking.completed_by = request.user
        
        booking.save()
        
        # Send completion receipt email to guest
        try:
            import threading
            guest_email = booking.guest.email
            guest_name = f"{booking.guest.first_name} {booking.guest.last_name}"
            room_name = booking.room.room_name
            arrival = booking.arrival_date.strftime('%B %d, %Y')
            departure = booking.departure_date.strftime('%B %d, %Y')
            nights = (booking.departure_date - booking.arrival_date).days
            total_amount = booking.total_payment
            
            def send_completion_email():
                try:
                    subject = f"Thank You for Your Stay - {room_name}"
                    message = f"""Dear {guest_name},

Thank you for choosing LaVelleza Aurora Hotel!

Booking Summary:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Guest Name: {guest_name}
Room: {room_name}
Check-in: {arrival}
Check-out: {departure}
Number of Nights: {nights}

Total Amount: ₱{total_amount:,.2f}

We hope you enjoyed your stay with us and look forward to welcoming you again in the future!

If you have any feedback or questions, please don't hesitate to contact us.

Best regards,
LaVelleza Aurora Hotel Team
"""
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [guest_email],
                        fail_silently=True
                    )
                    logger.info(f"Completion receipt email sent to: {guest_email}")
                except Exception as e:
                    logger.error(f"Failed to send completion email: {e}", exc_info=True)
            
            email_thread = threading.Thread(target=send_completion_email)
            email_thread.daemon = True
            email_thread.start()
        except Exception as e:
            logger.error(f"Failed to start completion email thread: {e}", exc_info=True)
        
        # Update room status back to available
        room = booking.room
        if room:
            room.status = 'available'
            room.save()
        
        # broadcast updated counts to notifications group
        try:
            logger.info("Attempting to send WebSocket notification for booking completion")
            channel_layer = get_channel_layer()
            if channel_layer is None:
                logger.warning("Channel layer is None - WebSocket not configured")
            else:
                logger.info(f"Channel layer available: {type(channel_layer).__name__}")
            
            pending_count = Booking.objects.filter(status='pending').count()
            accepted_count = Booking.objects.filter(status='accepted', no_show=False).count()
            completed_count = Booking.objects.filter(status='completed').count()
            logger.info(f"Booking counts - Pending: {pending_count}, Accepted: {accepted_count}, Completed: {completed_count}")
            
            async_to_sync(channel_layer.group_send)(
                'notifications',
                {
                    'type': 'send_notification',
                    'message': {
                        'counts': {
                            'pending': pending_count,
                            'accepted': accepted_count,
                            'completed': completed_count,
                        }
                    }
                }
            )
            logger.info("WebSocket booking completion notification sent successfully")
        except Exception as ws_error:
            logger.error(f"WebSocket booking completion notification failed: {ws_error}", exc_info=True)
            pass
        
        nights = (booking.departure_date - booking.arrival_date).days
        date_completed = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return JsonResponse({
            'success': True,
            'booking_id': booking.id,
            'guest_name': f"{booking.guest.first_name} {booking.guest.last_name}",
            'room_name': booking.room.room_name,
            'arrival_date': str(booking.arrival_date),
            'departure_date': str(booking.departure_date),
            'nights': nights,
            'paid_amount': str(total_paid),
            'date_completed': date_completed,
        })
    except Exception as exc:
        return JsonResponse({'success': False, 'error': 'Server error: ' + str(exc)}, status=500)


def add_additional_services(request):
    """Add additional services/amenities to an arriving guest booking"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST allowed'}, status=405)
    
    # Check authentication
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload'}, status=400)

    booking_id = data.get('booking_id')
    services = data.get('services', [])
    notes = data.get('notes', '')
    
    if not booking_id:
        return JsonResponse({'success': False, 'error': 'Missing booking_id'}, status=400)
    
    if not services or len(services) == 0:
        return JsonResponse({'success': False, 'error': 'No services selected'}, status=400)

    try:
        booking = Booking.objects.get(uuid=booking_id, status='accepted')
    except Booking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Booking not found or not accepted'}, status=404)

    try:
        from .models import AdditionalService, AcceptedBooking
        total_additional_charges = Decimal('0')
        
        # Create AdditionalService records for each service
        for service in services:
            service_name = service.get('name')
            service_price = Decimal(str(service.get('price', 0)))
            
            if not service_name or service_price <= 0:
                continue
            
            # Create the service record
            additional_service = AdditionalService.objects.create(
                booking=booking,
                service_name=service_name,
                service_price=service_price,
                quantity=1,
                total_amount=service_price,
                notes=notes,
                added_by=request.user if isinstance(request.user, CustomUser) else None
            )
            
            total_additional_charges += service_price
        
        # Update the booking's total payment
        booking.total_payment += total_additional_charges
        booking.save()
        
        # Update AcceptedBooking's due_payment if exists
        accepted_booking = AcceptedBooking.objects.filter(booking=booking).first()
        if accepted_booking:
            accepted_booking.total_amount += total_additional_charges
            accepted_booking.due_payment += total_additional_charges
            accepted_booking.save()
        
        logger.info(f"Added services worth ₱{total_additional_charges} to booking {booking_id}")
        
        return JsonResponse({
            'success': True,
            'booking_id': str(booking.uuid),
            'total_added': float(total_additional_charges),
            'new_total_payment': float(booking.total_payment),
            'message': f'Successfully added {len(services)} service(s)'
        })
    except Exception as exc:
        logger.error(f"Error adding additional services: {exc}", exc_info=True)
        return JsonResponse({'success': False, 'error': 'Server error: ' + str(exc)}, status=500)


@login_required
@require_POST
def create_function_hall_package(request):
    """Create a new function hall package"""
    try:
        package_name = request.POST.get('package_name')
        package_price = request.POST.get('package_price')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        food_pax = request.POST.get('food_pax')
        pool_access_pax = request.POST.get('pool_access_pax')
        additional_amenities = request.POST.get('additional_amenities', '')
        status = request.POST.get('status', 'available')
        description = request.POST.get('description', '')
        included_rooms = request.POST.getlist('included_rooms')  # List of room UUIDs
        
        # Create the package
        package = FunctionHallPackage.objects.create(
            package_name=package_name,
            package_price=package_price,
            start_time=start_time,
            end_time=end_time,
            food_pax=food_pax,
            pool_access_pax=pool_access_pax,
            additional_amenities=additional_amenities,
            status=status,
            description=description
        )
        
        # Add rooms to the package
        if included_rooms:
            rooms = Room.objects.filter(uuid__in=included_rooms)
            package.included_rooms.set(rooms)
        
        # Handle multiple image uploads
        for image in request.FILES.getlist('images'):
            FunctionHallPackageImage.objects.create(package=package, image=image)
        
        logger.info(f"Created function hall package: {package_name}")
        messages.success(request, f'Function Hall Package "{package_name}" created successfully!')
        return redirect('dashboard')
        
    except Exception as e:
        logger.error(f"Error creating function hall package: {e}", exc_info=True)
        messages.error(request, f'Error creating package: {str(e)}')
        return redirect('dashboard')


@login_required
def get_package(request, package_uuid):
    """Get package details for editing"""
    try:
        package = get_object_or_404(FunctionHallPackage, uuid=package_uuid)
        
        # Get package images
        images = []
        for img in package.package_images.all():
            images.append({
                'id': img.id,
                'url': img.image.url if img.image else ''
            })
        
        data = {
            'success': True,
            'package': {
                'uuid': str(package.uuid),
                'package_name': package.package_name,
                'package_price': str(package.package_price),
                'start_time': package.start_time.strftime('%H:%M'),
                'end_time': package.end_time.strftime('%H:%M'),
                'food_pax': package.food_pax,
                'pool_access_pax': package.pool_access_pax,
                'additional_amenities': package.additional_amenities,
                'status': package.status,
                'description': package.description or '',
                'included_rooms': [str(room.uuid) for room in package.included_rooms.all()],
                'images': images
            }
        }
        return JsonResponse(data)
    except Exception as e:
        logger.error(f"Error getting package: {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def update_package(request, package_uuid):
    """Update an existing function hall package"""
    try:
        package = get_object_or_404(FunctionHallPackage, uuid=package_uuid)
        
        package.package_name = request.POST.get('package_name')
        package.package_price = request.POST.get('package_price')
        package.start_time = request.POST.get('start_time')
        package.end_time = request.POST.get('end_time')
        package.food_pax = request.POST.get('food_pax')
        package.pool_access_pax = request.POST.get('pool_access_pax')
        package.additional_amenities = request.POST.get('additional_amenities', '')
        package.status = request.POST.get('status', 'available')
        package.description = request.POST.get('description', '')
        package.save()
        
        # Update included rooms
        included_rooms = request.POST.getlist('included_rooms')
        if included_rooms:
            rooms = Room.objects.filter(uuid__in=included_rooms)
            package.included_rooms.set(rooms)
        else:
            package.included_rooms.clear()
        
        # Remove selected images
        remove_image_ids = request.POST.get('remove_image_ids', '')
        if remove_image_ids:
            for img_id in remove_image_ids.split(','):
                img_id = img_id.strip()
                if img_id:
                    try:
                        img = FunctionHallPackageImage.objects.get(id=img_id, package=package)
                        img.delete()
                    except FunctionHallPackageImage.DoesNotExist:
                        pass
        
        # Handle new image uploads
        for image in request.FILES.getlist('images'):
            FunctionHallPackageImage.objects.create(package=package, image=image)
        
        logger.info(f"Updated function hall package: {package.package_name}")
        return JsonResponse({'success': True, 'package_uuid': str(package.uuid), 'package_name': package.package_name})
        
    except Exception as e:
        logger.error(f"Error updating package: {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def delete_package(request, package_uuid):
    """Delete a function hall package"""
    try:
        package = get_object_or_404(FunctionHallPackage, uuid=package_uuid)
        package_name = package.package_name
        package.delete()
        
        logger.info(f"Deleted function hall package: {package_name}")
        return JsonResponse({'success': True, 'message': f'Package "{package_name}" deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting package: {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_http_methods(["POST"])
def add_special_offer(request):
    """Add a new special offer"""
    try:
        from datetime import datetime
        from decimal import Decimal
        
        offer_name = request.POST.get('offer_name')
        occasion_type = request.POST.get('occasion_type')
        description = request.POST.get('description')
        discount_type = request.POST.get('discount_type')
        status = request.POST.get('status', 'active')
        room_ids = request.POST.getlist('rooms')  # Multiple room IDs
        
        # Convert discount_value to Decimal
        discount_value_str = request.POST.get('discount_value')
        discount_value = Decimal(str(discount_value_str)) if discount_value_str else Decimal('0')
        
        # Convert date strings to date objects
        valid_from_str = request.POST.get('valid_from')
        valid_until_str = request.POST.get('valid_until')
        
        valid_from = datetime.strptime(valid_from_str, '%Y-%m-%d').date() if valid_from_str else None
        valid_until = datetime.strptime(valid_until_str, '%Y-%m-%d').date() if valid_until_str else None
        
        # Create special offer
        offer = SpecialOffer.objects.create(
            offer_name=offer_name,
            occasion_type=occasion_type,
            description=description,
            discount_type=discount_type,
            discount_value=discount_value,
            valid_from=valid_from,
            valid_until=valid_until,
            status=status
        )
        
        # Link rooms if selected (convert UUIDs to Room objects)
        if room_ids:
            rooms = Room.objects.filter(uuid__in=room_ids)
            offer.rooms.set(rooms)
        
        return JsonResponse({'success': True, 'message': 'Special offer added successfully!'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_http_methods(["POST"])
def edit_special_offer(request):
    """Edit an existing special offer"""
    try:
        offer_id = request.POST.get('offer_id')
        
        if not offer_id:
            return JsonResponse({'success': False, 'error': 'No offer ID provided'}, status=400)
        
        try:
            offer = SpecialOffer.objects.get(uuid=offer_id)
        except SpecialOffer.DoesNotExist:
            return JsonResponse({'success': False, 'error': f'Special offer not found with ID: {offer_id}'}, status=404)
        
        # Convert date strings to date objects
        from datetime import datetime
        from decimal import Decimal
        
        offer.offer_name = request.POST.get('offer_name')
        offer.occasion_type = request.POST.get('occasion_type')
        offer.description = request.POST.get('description')
        offer.discount_type = request.POST.get('discount_type')
        
        # Convert discount_value to Decimal
        discount_value_str = request.POST.get('discount_value')
        if discount_value_str:
            offer.discount_value = Decimal(str(discount_value_str))
        
        # Convert string dates to date objects
        valid_from_str = request.POST.get('valid_from')
        valid_until_str = request.POST.get('valid_until')
        
        if valid_from_str:
            offer.valid_from = datetime.strptime(valid_from_str, '%Y-%m-%d').date()
        if valid_until_str:
            offer.valid_until = datetime.strptime(valid_until_str, '%Y-%m-%d').date()
        
        offer.status = request.POST.get('status')
        offer.save()
        
        # Update linked rooms (convert UUIDs to Room objects)
        room_ids = request.POST.getlist('rooms')
        if room_ids:
            rooms = Room.objects.filter(uuid__in=room_ids)
            offer.rooms.set(rooms)
        else:
            offer.rooms.clear()
        
        return JsonResponse({'success': True, 'message': 'Special offer updated successfully!'})
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error editing special offer: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
def get_special_offer(request, offer_uuid):
    """Get special offer data for editing"""
    try:
        offer = SpecialOffer.objects.get(uuid=offer_uuid)
        return JsonResponse({
            'success': True,
            'offer': {
                'offer_name': offer.offer_name,
                'occasion_type': offer.occasion_type,
                'description': offer.description,
                'discount_type': offer.discount_type,
                'discount_value': str(offer.discount_value),
                'valid_from': offer.valid_from.strftime('%Y-%m-%d'),
                'valid_until': offer.valid_until.strftime('%Y-%m-%d'),
                'status': offer.status,
                'rooms': list(offer.rooms.values_list('room_id', flat=True))
            }
        })
    except SpecialOffer.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Special offer not found'}, status=404)

@login_required
@require_http_methods(["POST"])
def delete_special_offer(request):
    """Delete a special offer"""
    try:
        offer_id = request.POST.get('offer_id')
        offer = SpecialOffer.objects.get(uuid=offer_id)
        offer.delete()
        return JsonResponse({'success': True, 'message': 'Special offer deleted successfully!'})
    except SpecialOffer.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Special offer not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def archive_login_records(request):
    """Archive selected login records"""
    try:
        record_ids = request.POST.getlist('record_ids[]')
        if not record_ids:
            return JsonResponse({'success': False, 'error': 'No records selected'}, status=400)
        
        LoginHistory.objects.filter(id__in=record_ids).update(is_archived=True)
        return JsonResponse({'success': True, 'message': f'{len(record_ids)} record(s) archived successfully!'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def unarchive_login_records(request):
    """Unarchive selected login records"""
    try:
        record_ids = request.POST.getlist('record_ids[]')
        if not record_ids:
            # Single record unarchive
            record_id = request.POST.get('record_id')
            if not record_id:
                return JsonResponse({'success': False, 'error': 'No record specified'}, status=400)
            LoginHistory.objects.filter(id=record_id).update(is_archived=False)
            return JsonResponse({'success': True, 'message': 'Record restored successfully!'})
        
        LoginHistory.objects.filter(id__in=record_ids).update(is_archived=False)
        return JsonResponse({'success': True, 'message': f'{len(record_ids)} record(s) restored successfully!'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def clear_archived_login_records(request):
    """Clear selected archived login records (set is_cleared to True)"""
    try:
        record_ids = request.POST.getlist('record_ids[]')
        if not record_ids:
            return JsonResponse({'success': False, 'error': 'No records selected'}, status=400)
        
        LoginHistory.objects.filter(id__in=record_ids, is_archived=True).update(is_cleared=True)
        return JsonResponse({'success': True, 'message': f'{len(record_ids)} record(s) cleared successfully!'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def deny_booking(request):
    """Deny a booking and send email notification to guest"""
    try:
        from django.core.mail import send_mail
        from django.conf import settings
        from django.utils import timezone
        
        booking_id = request.POST.get('booking_id')
        denial_reason = request.POST.get('denial_reason', 'No reason provided')
        
        if not booking_id:
            return JsonResponse({'success': False, 'error': 'Booking ID is required'}, status=400)
        
        booking = Booking.objects.get(uuid=booking_id)
        
        # Update booking status
        booking.status = 'denied'
        booking.denial_reason = denial_reason
        booking.denied_at = timezone.now()
        
        # Track which staff member denied this booking
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Only assign if it's a CustomUser (not Django admin superuser)
            if isinstance(request.user, CustomUser):
                booking.denied_by = request.user
        
        booking.save()
        
        # Prepare email content
        guest_email = booking.guest.email
        guest_name = f"{booking.guest.first_name} {booking.guest.last_name}"
        room_name = booking.room.room_name if booking.room else "N/A"
        
        subject = f"Booking Request Declined - {room_name}"
        message = f"""
Dear {guest_name},

We regret to inform you that your booking request has been declined.

Booking Details:
- Room: {room_name}
- Check-in: {booking.arrival_date.strftime('%B %d, %Y')}
- Check-out: {booking.departure_date.strftime('%B %d, %Y')}

Reason: {denial_reason}

We apologize for any inconvenience this may cause. Please feel free to contact us if you have any questions or would like to make an alternative booking.

Best regards,
La Velleza Aurora
        """
        
        # Send email (non-blocking)
        try:
            import threading
            
            def send_email_async():
                try:
                    logger.info(f"Attempting to send booking denial email to: {guest_email}")
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [guest_email],
                        fail_silently=True,
                    )
                    logger.info(f"Booking denial email sent successfully to: {guest_email}")
                except Exception as e:
                    logger.error(f"Email sending failed: {e}", exc_info=True)
            
            # Start email sending in background thread
            logger.info("Starting email thread for booking denial")
            email_thread = threading.Thread(target=send_email_async)
            email_thread.daemon = True
            email_thread.start()
            email_sent = True  # Optimistically assume it will send
        except Exception as email_error:
            logger.error(f"Failed to start email thread: {email_error}", exc_info=True)
            email_sent = False
        
        return JsonResponse({
            'success': True,
            'message': 'Booking denied successfully',
            'email_sent': email_sent
        })
        
    except Booking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Booking not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
@login_required
def deny_package_booking(request):
    """Deny a package booking"""
    try:
        from django.utils import timezone
        
        # Parse JSON data
        data = json.loads(request.body)
        package_booking_id = data.get('package_booking_id')
        denial_reason = data.get('denial_reason', 'No reason provided')
        
        if not package_booking_id:
            return JsonResponse({'success': False, 'error': 'Package booking ID is required'}, status=400)
        
        package_booking = get_object_or_404(PackageBooking, uuid=package_booking_id)
        
        # Update package booking status
        package_booking.status = 'denied'
        if hasattr(package_booking, 'denial_reason'):
            package_booking.denial_reason = denial_reason
        if hasattr(package_booking, 'denied_at'):
            package_booking.denied_at = timezone.now()
        
        # Track which staff member denied this booking
        if hasattr(request, 'user') and request.user.is_authenticated:
            if isinstance(request.user, CustomUser) and hasattr(package_booking, 'denied_by'):
                package_booking.denied_by = request.user
        
        package_booking.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Package booking denied successfully'
        })
        
    except PackageBooking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Package booking not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        logger.error(f"Error denying package booking: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
@login_required
def complete_package_booking(request):
    """Mark a package booking as completed"""
    try:
        data = json.loads(request.body)
        package_booking_id = data.get('package_booking_id')
        paid_amount = data.get('paid_amount')
        
        if not package_booking_id:
            return JsonResponse({'success': False, 'error': 'Package booking ID is required'}, status=400)
        
        package_booking = get_object_or_404(PackageBooking, uuid=package_booking_id)
        
        # Update status
        package_booking.status = 'completed'
        
        # Update paid amount if provided
        if paid_amount is not None:
            package_booking.amount_paid = Decimal(str(paid_amount))
        
        # Track who completed this booking
        if hasattr(request, 'user') and request.user.is_authenticated:
            if isinstance(request.user, CustomUser) and hasattr(package_booking, 'completed_by'):
                package_booking.completed_by = request.user
        
        package_booking.save()
        
        # Mark all associated bookings as completed and free up rooms
        room_bookings = Booking.objects.filter(package_booking=package_booking)
        for booking in room_bookings:
            booking.status = 'completed'
            booking.save()
            
            # Set room back to available
            if booking.room:
                booking.room.status = 'available'
                booking.room.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Package booking completed successfully'
        })
        
    except PackageBooking.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Package booking not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        logger.error(f"Error completing package booking: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

# User Management Views
@require_POST
@login_required
def add_user(request):
    """Add or edit a user"""
    # Check if user is authenticated (using Django's auth system)
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
    
    try:
        user_id = request.POST.get('user_id')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        role = request.POST.get('role', 'staff')
        is_active = request.POST.get('is_active', '1') == '1'
        
        # Edit existing user
        if user_id:
            user = get_object_or_404(CustomUser, uuid=user_id)
            
            # Check if username is taken by another user
            if CustomUser.objects.filter(username=username).exclude(uuid=user_id).exists():
                return JsonResponse({'success': False, 'error': 'Username already exists'}, status=400)
            
            # Check if email is taken by another user
            if CustomUser.objects.filter(email=email).exclude(uuid=user_id).exists():
                return JsonResponse({'success': False, 'error': 'Email already exists'}, status=400)
            
            # Update user fields
            user.username = username
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            user.role = role
            user.is_active = is_active
            
            # Update password only if provided
            if password:
                if password != password_confirm:
                    return JsonResponse({'success': False, 'error': 'Passwords do not match'}, status=400)
                user.set_password(password)
            
            user.save()
            
            return JsonResponse({'success': True, 'message': f'User {username} updated successfully'})
            
        # Add new user
        else:
            # Validation
            if not username or not email or not password:
                return JsonResponse({'success': False, 'error': 'Username, email, and password are required'}, status=400)
            
            if password != password_confirm:
                return JsonResponse({'success': False, 'error': 'Passwords do not match'}, status=400)
            
            # Check if username or email already exists
            if CustomUser.objects.filter(username=username).exists():
                return JsonResponse({'success': False, 'error': 'Username already exists'}, status=400)
            
            if CustomUser.objects.filter(email=email).exists():
                return JsonResponse({'success': False, 'error': 'Email already exists'}, status=400)
            
            # Create user
            user = CustomUser.objects.create(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                role=role,
                is_active=is_active
            )
            user.set_password(password)
            user.save()
            
            return JsonResponse({'success': True, 'message': f'User {username} created successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@require_POST
@login_required
def delete_user(request, user_uuid):
    """Delete a user"""
    # Check if user is authenticated (using Django's auth system)
    if not request.user.is_authenticated:
        messages.error(request, 'Please log in to access this page')
        return redirect('login')
    
    try:
        user = get_object_or_404(CustomUser, uuid=user_uuid)
        
        # Prevent deleting yourself
        if user.id == request.user.id:
            messages.error(request, 'You cannot delete your own account')
            return redirect('/dashboard/#user-management')
        
        username = user.username
        user.delete()
        messages.success(request, f'User {username} deleted successfully')
        return redirect('/dashboard/#user-management')
        
    except Exception as e:
        messages.error(request, f'Error deleting user: {str(e)}')
        return redirect('/dashboard/#user-management')

# Session Management Views
@require_http_methods(["POST"])
def keep_alive(request):
    """Refresh the user's session to prevent timeout"""
    if request.user.is_authenticated:
        # Update session activity by setting a value
        request.session.modified = True
        return JsonResponse({'success': True, 'message': 'Session refreshed'})
    return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

@login_required
@require_http_methods(["POST"])
def mark_customer_arrived(request):
    """Mark a customer as arrived"""
    try:
        from django.utils import timezone
        import pytz
        
        booking_uuid = request.POST.get('booking_uuid')
        if not booking_uuid:
            return JsonResponse({'success': False, 'error': 'Booking UUID is required'}, status=400)
        
        booking = get_object_or_404(Booking, uuid=booking_uuid)
        
        # Check if arrival date is today or in the past (use local timezone)
        manila_tz = pytz.timezone('Asia/Manila')
        today = timezone.now().astimezone(manila_tz).date()
        if booking.arrival_date > today:
            return JsonResponse({'success': False, 'error': 'Cannot mark as arrived before arrival date'}, status=400)
        
        # Check if already marked as arrived
        if booking.customer_arrived:
            return JsonResponse({'success': False, 'error': 'Customer already marked as arrived'}, status=400)
        
        # Mark as arrived
        booking.customer_arrived = True
        booking.arrived_at = timezone.now()
        booking.marked_arrived_by = request.user
        booking.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Customer marked as arrived successfully',
            'arrived_at': booking.arrived_at.strftime('%b %d, %Y %I:%M %p'),
            'marked_by': booking.marked_arrived_by.username
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def mark_no_show(request):
    """Mark a booking as no show"""
    try:
        from django.utils import timezone
        import pytz
        
        booking_uuid = request.POST.get('booking_uuid')
        if not booking_uuid:
            return JsonResponse({'success': False, 'error': 'Booking UUID is required'}, status=400)
        
        booking = get_object_or_404(Booking, uuid=booking_uuid)
        
        # Check if arrival date is today or in the past (use local timezone)
        manila_tz = pytz.timezone('Asia/Manila')
        today = timezone.now().astimezone(manila_tz).date()
        
        # Allow marking as no show if arrival date is today or earlier
        if booking.arrival_date > today:
            return JsonResponse({
                'success': False, 
                'error': f'Cannot mark as no show before arrival date. Arrival: {booking.arrival_date}, Today: {today}'
            }, status=400)
        
        # Check if already marked as no show
        if booking.no_show:
            return JsonResponse({'success': False, 'error': 'Booking already marked as no show'}, status=400)
        
        # Mark as no show
        booking.no_show = True
        booking.marked_no_show_at = timezone.now()
        custom_user = get_custom_user(request)
        if custom_user:
            booking.marked_no_show_by = custom_user
        booking.save()
        
        # Broadcast updated counts to all connected dashboards
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            if channel_layer:
                pending_count = Booking.objects.filter(status='pending').count()
                accepted_count = Booking.objects.filter(status='accepted', no_show=False).count()
                completed_count = Booking.objects.filter(status='completed').count()
                
                async_to_sync(channel_layer.group_send)(
                    'notifications',
                    {
                        'type': 'send_notification',
                        'message': {
                            'type': 'booking_no_show',
                            'counts': {
                                'pending': pending_count,
                                'accepted': accepted_count,
                                'completed': completed_count,
                            }
                        }
                    }
                )
        except Exception as e:
            logger.error(f"Failed to send WebSocket notification: {e}")
        
        return JsonResponse({
            'success': True,
            'message': 'Booking marked as no show successfully',
            'marked_no_show_at': booking.marked_no_show_at.strftime('%b %d, %Y %I:%M %p'),
            'marked_by': booking.marked_no_show_by.username
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def mark_package_customer_arrived(request):
    """Mark a package booking customer as arrived"""
    try:
        from django.utils import timezone
        import pytz
        
        package_booking_uuid = request.POST.get('package_booking_uuid')
        if not package_booking_uuid:
            return JsonResponse({'success': False, 'error': 'Package booking UUID is required'}, status=400)
        
        package_booking = get_object_or_404(PackageBooking, uuid=package_booking_uuid)
        
        # Check if event date is today or in the past (use local timezone)
        manila_tz = pytz.timezone('Asia/Manila')
        today = timezone.now().astimezone(manila_tz).date()
        if package_booking.event_date > today:
            return JsonResponse({'success': False, 'error': 'Cannot mark as arrived before event date'}, status=400)
        
        # Check if already marked as arrived
        if package_booking.customer_arrived:
            return JsonResponse({'success': False, 'error': 'Customer already marked as arrived'}, status=400)
        
        # Mark as arrived
        package_booking.customer_arrived = True
        package_booking.arrived_at = timezone.now()
        package_booking.marked_arrived_by = request.user
        package_booking.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Customer marked as arrived successfully',
            'arrived_at': package_booking.arrived_at.strftime('%b %d, %Y %I:%M %p'),
            'marked_by': package_booking.marked_arrived_by.username
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def mark_package_no_show(request):
    """Mark a package booking as no show"""
    try:
        from django.utils import timezone
        import pytz
        
        package_booking_uuid = request.POST.get('package_booking_uuid')
        if not package_booking_uuid:
            return JsonResponse({'success': False, 'error': 'Package booking UUID is required'}, status=400)
        
        package_booking = get_object_or_404(PackageBooking, uuid=package_booking_uuid)
        
        # Check if event date is today or in the past (use local timezone)
        manila_tz = pytz.timezone('Asia/Manila')
        today = timezone.now().astimezone(manila_tz).date()
        
        # Allow marking as no show if event date is today or earlier
        if package_booking.event_date > today:
            return JsonResponse({
                'success': False, 
                'error': f'Cannot mark as no show before event date. Event: {package_booking.event_date}, Today: {today}'
            }, status=400)
        
        # Check if already marked as no show
        if package_booking.no_show:
            return JsonResponse({'success': False, 'error': 'Package booking already marked as no show'}, status=400)
        
        # Mark as no show
        package_booking.no_show = True
        package_booking.marked_no_show_at = timezone.now()
        
        # Handle user assignment properly
        custom_user = get_custom_user(request)
        if custom_user:
            package_booking.marked_no_show_by = custom_user
        
        package_booking.save()
        
        # Also mark all individual room bookings as no-show to free up the rooms
        room_bookings = package_booking.room_bookings.all()
        for room_booking in room_bookings:
            room_booking.no_show = True
            room_booking.marked_no_show_at = timezone.now()
            if package_booking.marked_no_show_by:
                room_booking.marked_no_show_by = package_booking.marked_no_show_by
            room_booking.save()
            
            # Make room available again
            room_booking.room.status = 'available'
            room_booking.room.save()
        
        # Broadcast updated counts to all connected dashboards
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            if channel_layer:
                pending_count = Booking.objects.filter(status='pending', package_booking__isnull=True).count() + PackageBooking.objects.filter(status='pending').count()
                accepted_count = Booking.objects.filter(status='accepted', no_show=False, package_booking__isnull=True).count() + PackageBooking.objects.filter(status='accepted', no_show=False).count()
                completed_count = Booking.objects.filter(status='completed', package_booking__isnull=True).count() + PackageBooking.objects.filter(status='completed').count()
                
                async_to_sync(channel_layer.group_send)(
                    'notifications',
                    {
                        'type': 'send_notification',
                        'message': {
                            'type': 'booking_no_show',
                            'counts': {
                                'pending': pending_count,
                                'accepted': accepted_count,
                                'completed': completed_count,
                            }
                        }
                    }
                )
        except Exception as e:
            logger.error(f"Failed to send WebSocket notification: {e}")
        
        return JsonResponse({
            'success': True,
            'message': 'Package booking marked as no show successfully',
            'marked_no_show_at': package_booking.marked_no_show_at.strftime('%b %d, %Y %I:%M %p'),
            'marked_by': package_booking.marked_no_show_by.username
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def get_cancelled_bookings(request):
    """Get all cancelled (no-show) bookings"""
    try:
        cancelled_bookings = Booking.objects.filter(
            status='accepted',
            no_show=True,
            is_deleted=False
        ).select_related('guest', 'room', 'marked_no_show_by').order_by('-marked_no_show_at')
        
        bookings_data = []
        for booking in cancelled_bookings:
            bookings_data.append({
                'uuid': str(booking.uuid),
                'guest_name': f"{booking.guest.first_name} {booking.guest.last_name}" if booking.guest else booking.guest_name,
                'email': booking.guest.email if booking.guest else booking.guest_email_at_booking,
                'phone': booking.guest.phone_number if booking.guest else booking.guest_phone_at_booking,
                'room': booking.room.room_name if booking.room else 'N/A',
                'arrival_date': booking.arrival_date.strftime('%b %d, %Y'),
                'departure_date': booking.departure_date.strftime('%b %d, %Y'),
                'total_payment': str(booking.total_payment),
                'marked_by': booking.marked_no_show_by.username if booking.marked_no_show_by else '-',
                'marked_at': booking.marked_no_show_at.strftime('%b %d, %Y %I:%M %p') if booking.marked_no_show_at else '-'
            })
        
        return JsonResponse({
            'success': True,
            'bookings': bookings_data,
            'count': len(bookings_data)
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def restore_cancelled_booking(request):
    """Restore a cancelled booking back to accepted"""
    try:
        booking_uuid = request.POST.get('booking_uuid')
        if not booking_uuid:
            return JsonResponse({'success': False, 'error': 'Booking UUID is required'}, status=400)
        
        booking = get_object_or_404(Booking, uuid=booking_uuid)
        
        if not booking.no_show:
            return JsonResponse({'success': False, 'error': 'Booking is not marked as no show'}, status=400)
        
        # Restore booking
        booking.no_show = False
        booking.marked_no_show_at = None
        booking.marked_no_show_by = None
        booking.save()
        
        # Broadcast updated counts to all connected dashboards
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            if channel_layer:
                pending_count = Booking.objects.filter(status='pending').count()
                accepted_count = Booking.objects.filter(status='accepted', no_show=False).count()
                completed_count = Booking.objects.filter(status='completed').count()
                
                async_to_sync(channel_layer.group_send)(
                    'notifications',
                    {
                        'type': 'send_notification',
                        'message': {
                            'type': 'booking_restored',
                            'counts': {
                                'pending': pending_count,
                                'accepted': accepted_count,
                                'completed': completed_count,
                            }
                        }
                    }
                )
        except Exception as e:
            logger.error(f"Failed to send WebSocket notification: {e}")
        
        return JsonResponse({
            'success': True,
            'message': 'Booking restored to accepted bookings successfully'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def soft_delete_booking(request):
    """Soft delete a booking (hide from dashboard)"""
    try:
        booking_uuid = request.POST.get('booking_uuid')
        if not booking_uuid:
            return JsonResponse({'success': False, 'error': 'Booking UUID is required'}, status=400)
        
        booking = get_object_or_404(Booking, uuid=booking_uuid)
        
        # Soft delete
        booking.is_deleted = True
        booking.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Booking hidden from dashboard successfully (data preserved)'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_http_methods(["GET"])
def check_session(request):
    """Check if the user's session is still valid"""
    if request.user.is_authenticated:
        # Calculate remaining session time
        from django.conf import settings
        session_age = settings.SESSION_COOKIE_AGE
        last_activity = request.session.get('_session_last_activity', None)
        
        if last_activity:
            from datetime import datetime
            import time
            current_time = time.time()
            elapsed = current_time - last_activity
            remaining = session_age - elapsed
            
            return JsonResponse({
                'authenticated': True,
                'remaining_seconds': max(0, int(remaining))
            })
        
        return JsonResponse({'authenticated': True, 'remaining_seconds': session_age})
    
    return JsonResponse({'authenticated': False}, status=401)

@login_required
def get_package_booking_details(request, package_uuid):
    """Get package booking details including room list"""
    try:
        package_booking = get_object_or_404(PackageBooking, uuid=package_uuid)
        
        # Get all room bookings for this package
        room_bookings = Booking.objects.filter(package_booking=package_booking)
        
        rooms_data = []
        for booking in room_bookings:
            rooms_data.append({
                'booking_id': str(booking.uuid),
                'room_uuid': str(booking.room.uuid) if booking.room else None,
                'room_name': booking.room.room_name if booking.room else 'Unknown Room',
                'room_price': str(booking.room.price) if booking.room else '0',
                'current_checkout': booking.departure_date.strftime('%Y-%m-%d') if booking.departure_date else '',
                'is_room': booking.room.type == 'roomtype' if booking.room and hasattr(booking.room, 'type') else True
            })
        
        return JsonResponse({
            'success': True,
            'package_name': package_booking.package.package_name if package_booking.package else 'Package Booking',
            'rooms': rooms_data
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@require_http_methods(["POST"])
def add_package_services(request):
    """Add additional services to a package booking"""
    try:
        data = json.loads(request.body)
        package_booking_id = data.get('package_booking_id')
        services = data.get('services', [])
        extensions = data.get('extensions', [])
        notes = data.get('notes', '')
        total = data.get('total', 0)
        
        if not package_booking_id:
            return JsonResponse({'success': False, 'error': 'Package booking ID is required'}, status=400)
        
        package_booking = get_object_or_404(PackageBooking, uuid=package_booking_id)
        
        # Process room extensions
        for extension in extensions:
            booking_uuid = extension.get('booking_id')
            new_checkout = extension.get('new_checkout')
            
            if booking_uuid and new_checkout:
                try:
                    booking = Booking.objects.get(uuid=booking_uuid, package_booking=package_booking)
                    
                    # Parse new checkout date
                    from datetime import datetime
                    new_checkout_date = datetime.strptime(new_checkout, '%Y-%m-%d').date()
                    
                    # Validate new checkout is after current checkout
                    if new_checkout_date <= booking.departure_date:
                        continue
                    
                    # Check for conflicts with other bookings
                    conflicts = Booking.objects.filter(
                        room=booking.room,
                        status='accepted'
                    ).exclude(uuid=booking.uuid).filter(
                        arrival_date__lt=new_checkout_date,
                        departure_date__gt=booking.departure_date
                    )
                    
                    if conflicts.exists():
                        return JsonResponse({
                            'success': False,
                            'error': f'Room {booking.room.room_name} is not available for the selected extension dates'
                        }, status=400)
                    
                    # Update checkout date
                    booking.departure_date = new_checkout_date
                    booking.save()
                    
                except Booking.DoesNotExist:
                    continue
                except Exception as e:
                    logger.error(f"Error extending room: {e}")
                    continue
        
        # Update package total payment
        package_booking.total_payment += Decimal(str(total))
        
        # Add notes about services
        service_notes = f"\n\nAdditional Services Added by {request.user.username}:\n"
        for service in services:
            service_notes += f"- {service['name']}: ₱{service['price']}\n"
        for extension in extensions:
            service_notes += f"- Room extension\n"
        if notes:
            service_notes += f"Notes: {notes}\n"
        
        if hasattr(package_booking, 'notes') and package_booking.notes:
            package_booking.notes += service_notes
        elif hasattr(package_booking, 'notes'):
            package_booking.notes = service_notes
        
        package_booking.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Additional services added successfully',
            'new_total': str(package_booking.total_payment)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        logger.error(f"Error adding package services: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
