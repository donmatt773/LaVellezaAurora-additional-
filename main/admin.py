from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.shortcuts import redirect
from django.urls import reverse
from .models import Room, RoomImage, Guest, Booking, PackageBooking, AcceptedBooking, CompletedBooking, SpecialOffer, LoginHistory, CustomUser, AdditionalService, FunctionHallPackage, FunctionHallPackageImage


class CustomAdminSite(AdminSite):
    """Custom admin site that prevents CustomUser from accessing"""
    
    def has_permission(self, request):
        """
        Only allow Django User (superuser/staff) to access admin.
        Block CustomUser from accessing.
        """
        if not request.user.is_authenticated:
            return False
        
        # Force evaluation of lazy user object
        user = request.user._wrapped if hasattr(request.user, '_wrapped') else request.user
        
        # Check the actual class name to distinguish between User and CustomUser
        user_class_name = user.__class__.__name__
        
        # Allow if this is Django's User (not CustomUser) and is staff/superuser
        if user_class_name == 'User' and user.__class__.__module__ == 'django.contrib.auth.models':
            return user.is_active and (user.is_staff or user.is_superuser)
        
        # Deny CustomUser or any other type
        return False


# Create custom admin site instance
admin_site = CustomAdminSite(name='customadmin')

# Register your models here.
class RoomAdmin(admin.ModelAdmin):
    list_display = ('room_id', 'room_name', 'price', 'capacity', 'status', 'type')
    search_fields = ('room_name',)
    list_filter = ('status', 'type')

class RoomImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'room', 'uploaded_at')

class GuestAdmin(admin.ModelAdmin):
    list_display = ('id', 'first_name', 'last_name', 'email', 'phone_number')
    search_fields = ('first_name', 'last_name', 'email', 'phone_number')

class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'guest', 'room', 'arrival_date', 'departure_date', 'status', 'total_payment', 'seen', 'date_created')
    list_filter = ('status', 'seen')
    search_fields = ('guest__first_name', 'guest__last_name', 'room__room_name')

class PackageBookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'guest', 'package', 'event_date', 'status', 'total_payment', 'get_room_count', 'seen', 'date_created')
    list_filter = ('status', 'seen')
    search_fields = ('guest__first_name', 'guest__last_name', 'package__package_name')
    readonly_fields = ('date_created', 'get_room_names')
    
    def get_room_count(self, obj):
        return obj.get_room_count()
    get_room_count.short_description = 'Rooms'
    
    def get_room_names(self, obj):
        return obj.get_room_names()
    get_room_names.short_description = 'Included Rooms'

class AcceptedBookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'total_amount', 'amount_paid', 'due_payment', 'date_accepted')
    readonly_fields = ('date_accepted',)
    search_fields = ('booking__guest__first_name', 'booking__guest__last_name', 'booking__room__room_name')
    list_filter = ('date_accepted',)

class CompletedBookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'total_amount', 'total_paid', 'final_payment', 'date_completed')
    readonly_fields = ('date_completed',)
    search_fields = ('booking__guest__first_name', 'booking__guest__last_name', 'booking__room__room_name')
    list_filter = ('date_completed',)

class SpecialOfferAdmin(admin.ModelAdmin):
    list_display = ('id', 'offer_name', 'occasion_type', 'discount_type', 'discount_value', 'valid_from', 'valid_until', 'status', 'get_rooms_display')
    list_filter = ('status', 'occasion_type', 'discount_type', 'valid_from', 'valid_until')
    search_fields = ('offer_name', 'description')
    readonly_fields = ('date_created',)
    filter_horizontal = ('rooms',)  # Nice UI for selecting multiple rooms
    
    def get_rooms_display(self, obj):
        return obj.get_applicable_rooms()
    get_rooms_display.short_description = 'Applicable Rooms'

class LoginHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'user', 'login_successful', 'login_time', 'logout_time', 'session_duration', 'ip_address', 'is_archived', 'is_cleared')
    list_filter = ('login_successful', 'is_archived', 'is_cleared', 'login_time', 'logout_time')
    search_fields = ('username', 'email', 'ip_address')
    readonly_fields = ('user', 'username', 'email', 'login_time', 'logout_time', 'session_duration', 'session_key', 'ip_address', 'user_agent', 'login_successful')
    ordering = ('-login_time',)
    
    def has_add_permission(self, request):
        # Prevent manual addition of login records
        return False

class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('uuid', 'username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'date_joined', 'last_login')
    list_filter = ('role', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    readonly_fields = ('uuid', 'date_joined', 'last_login', 'password')
    ordering = ('-date_joined',)
    
    fieldsets = (
        ('User Information', {
            'fields': ('uuid', 'username', 'email', 'first_name', 'last_name')
        }),
        ('Authentication', {
            'fields': ('password',)
        }),
        ('Permissions', {
            'fields': ('role', 'is_active')
        }),
        ('Important Dates', {
            'fields': ('date_joined', 'last_login')
        }),
    )

class AdditionalServiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'service_name', 'service_price', 'quantity', 'total_amount', 'added_by', 'date_added')
    list_filter = ('service_name', 'date_added')
    search_fields = ('booking__guest__first_name', 'booking__guest__last_name', 'service_name', 'notes')
    readonly_fields = ('uuid', 'date_added', 'total_amount')
    ordering = ('-date_added',)
    
    fieldsets = (
        ('Service Information', {
            'fields': ('uuid', 'booking', 'service_name', 'service_price', 'quantity', 'total_amount')
        }),
        ('Tracking', {
            'fields': ('added_by', 'date_added', 'notes')
        }),
    )

class FunctionHallPackageAdmin(admin.ModelAdmin):
    list_display = ('package_name', 'package_price', 'start_time', 'end_time', 'food_pax', 'pool_access_pax', 'status', 'date_created')
    list_filter = ('status', 'date_created')
    search_fields = ('package_name', 'description')
    readonly_fields = ('uuid', 'date_created')
    filter_horizontal = ('included_rooms',)
    ordering = ('-date_created',)
    
    fieldsets = (
        ('Package Information', {
            'fields': ('uuid', 'package_name', 'package_price', 'description')
        }),
        ('Time Duration', {
            'fields': ('start_time', 'end_time')
        }),
        ('Inclusions', {
            'fields': ('included_rooms', 'food_pax', 'pool_access_pax', 'additional_amenities')
        }),
        ('Status', {
            'fields': ('status', 'date_created')
        }),
    )

class FunctionHallPackageImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'package', 'uploaded_at')
    readonly_fields = ('uploaded_at',)

# Register all models with the custom admin site
admin_site.register(User, UserAdmin)
admin_site.register(CustomUser, CustomUserAdmin)
admin_site.register(Room, RoomAdmin)
admin_site.register(RoomImage, RoomImageAdmin)
admin_site.register(Guest, GuestAdmin)
admin_site.register(Booking, BookingAdmin)
admin_site.register(PackageBooking, PackageBookingAdmin)
admin_site.register(AcceptedBooking, AcceptedBookingAdmin)
admin_site.register(CompletedBooking, CompletedBookingAdmin)
admin_site.register(SpecialOffer, SpecialOfferAdmin)
admin_site.register(LoginHistory, LoginHistoryAdmin)
admin_site.register(AdditionalService, AdditionalServiceAdmin)
admin_site.register(FunctionHallPackage, FunctionHallPackageAdmin)
admin_site.register(FunctionHallPackageImage, FunctionHallPackageImageAdmin)
