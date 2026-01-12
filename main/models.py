from django.db import models
from django.contrib.auth.hashers import make_password, check_password
import uuid

# Custom User Model
class CustomUser(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('staff', 'Staff'),
    ]
    
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)  # Will store hashed password
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='staff')
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(null=True, blank=True)
    
    def set_password(self, raw_password):
        """Hash and set the password"""
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        """Check if the provided password matches the stored hash"""
        return check_password(raw_password, self.password)
    
    @property
    def is_authenticated(self):
        """Always return True for active users - required by Django auth"""
        return True
    
    @property
    def is_anonymous(self):
        """Always return False - required by Django auth"""
        return False
    
    @property
    def pk(self):
        """Return the primary key - required by Django auth"""
        return self.id
    
    @property
    def is_staff(self):
        """CustomUser should never access Django admin - always return False"""
        return False
    
    @property
    def is_superuser(self):
        """CustomUser should never have superuser access - always return False"""
        return False
    
    def get_username(self):
        """Return the username - required by Django auth"""
        return self.username
    
    def has_perm(self, perm, obj=None):
        """Required by Django admin - CustomUser has no Django permissions"""
        return False
    
    def has_module_perms(self, app_label):
        """Required by Django admin - CustomUser has no module permissions"""
        return False
    
    def has_permission(self, tab_name):
        """Check if user has permission to access a specific tab"""
        if self.role == 'admin':
            return True
        # Staff can only access Management and Booking Management
        staff_allowed_tabs = ['sessions-tab', 'bookings-tab']
        return tab_name in staff_allowed_tabs
    
    def __str__(self):
        return f"{self.username} ({self.role})"
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

# Create your models here.
class Room(models.Model):
    room_id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    room_name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    capacity = models.PositiveIntegerField()
    amenities = models.TextField()
    description = models.TextField(blank=True, null=True)
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('occupied', 'Occupied'),
        ('maintenance', 'Maintenance'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    TYPE_CHOICES = [
        ('roomtype', 'Room Type'),
        ('housetype', 'House Type'),
        ('functional', 'Functional'),
    ]
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='roomtype')

    def __str__(self):
        return f"{self.room_name} (ID: {self.room_id})"

class RoomImage(models.Model):
    room = models.ForeignKey(Room, related_name='room_images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='room_images/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.room.room_name}"


class Guest(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default="")
    province = models.CharField(max_length=100, default="")
    municipality = models.CharField(max_length=100, default="")
    zip_code = models.CharField(max_length=20, default="")

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class PackageBooking(models.Model):
    """Parent model for package bookings that groups multiple room bookings"""
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    guest = models.ForeignKey(Guest, on_delete=models.CASCADE, related_name='package_bookings')
    package = models.ForeignKey('FunctionHallPackage', on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    event_date = models.DateField()
    total_payment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('completed', 'Completed'),
        ('denied', 'Denied'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    date_created = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)
    
    # Guest snapshot fields (preserve booking-time data)
    guest_name_at_booking = models.CharField(max_length=200, blank=True)
    guest_email_at_booking = models.EmailField(blank=True)
    guest_phone_at_booking = models.CharField(max_length=20, blank=True)
    
    # Staff tracking fields
    accepted_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='accepted_package_bookings')
    denied_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='denied_package_bookings')
    completed_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='completed_package_bookings')
    
    # Denial fields
    denial_reason = models.TextField(blank=True, null=True)
    denied_at = models.DateTimeField(blank=True, null=True)
    
    # Customer arrival tracking
    customer_arrived = models.BooleanField(default=False)
    arrived_at = models.DateTimeField(null=True, blank=True)
    marked_arrived_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_package_arrivals')
    
    # No show tracking
    no_show = models.BooleanField(default=False)
    marked_no_show_at = models.DateTimeField(null=True, blank=True)
    marked_no_show_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_package_no_shows')
    
    # Soft delete
    is_deleted = models.BooleanField(default=False)
    
    def __str__(self):
        package_name = self.package.package_name if self.package else "Unknown Package"
        return f"Package Booking: {package_name} for {self.guest} on {self.event_date}"
    
    def get_room_count(self):
        """Return number of rooms in this package booking"""
        return self.room_bookings.count()
    
    def get_room_names(self):
        """Return comma-separated list of room names"""
        return ", ".join([booking.room.room_name for booking in self.room_bookings.all() if booking.room])
    
    class Meta:
        ordering = ['-date_created']
        verbose_name = 'Package Booking'
        verbose_name_plural = 'Package Bookings'

class Booking(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    guest = models.ForeignKey(Guest, on_delete=models.CASCADE, related_name='bookings')
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    package_booking = models.ForeignKey(PackageBooking, on_delete=models.CASCADE, null=True, blank=True, related_name='room_bookings')
    arrival_date = models.DateField()
    departure_date = models.DateField()
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('completed', 'Completed'),
        ('denied', 'Denied'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    date_created = models.DateTimeField(auto_now_add=True)
    total_payment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    seen = models.BooleanField(default=False)
    
    # Special offer fields
    special_offer = models.ForeignKey('SpecialOffer', on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    original_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Staff tracking fields
    accepted_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='accepted_bookings')
    denied_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='denied_bookings')
    completed_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='completed_bookings')
    
    # Denial fields
    denial_reason = models.TextField(blank=True, null=True)
    denied_at = models.DateTimeField(blank=True, null=True)
    
    # Guest snapshot fields (preserve booking-time data)
    guest_name_at_booking = models.CharField(max_length=200, blank=True)
    guest_email_at_booking = models.EmailField(blank=True)
    guest_phone_at_booking = models.CharField(max_length=20, blank=True)
    
    # Customer arrival tracking
    customer_arrived = models.BooleanField(default=False)
    arrived_at = models.DateTimeField(null=True, blank=True)
    marked_arrived_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_arrivals')
    
    # No show tracking
    no_show = models.BooleanField(default=False)
    marked_no_show_at = models.DateTimeField(null=True, blank=True)
    marked_no_show_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_no_shows')
    
    # Soft delete
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f"Booking for {self.guest} in {self.room} ({self.arrival_date} - {self.departure_date})"

class AcceptedBooking(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='accepted_bookings')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_payment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    date_accepted = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"AcceptedBooking for Booking #{self.booking.id} - ₱{self.total_amount}"

class CompletedBooking(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='completed_bookings')
    accepted_booking = models.ForeignKey(AcceptedBooking, on_delete=models.SET_NULL, null=True, blank=True, related_name='completed_records')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    total_paid = models.DecimalField(max_digits=12, decimal_places=2)
    final_payment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    date_completed = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"CompletedBooking for Booking #{self.booking.id} - ₱{self.total_paid} paid"

class SpecialOffer(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    offer_name = models.CharField(max_length=200)
    description = models.TextField()
    
    # Occasion type for the offer
    OCCASION_CHOICES = [
        ('holiday', 'Holiday Offer'),
        ('anniversary', 'Anniversary Offer'),
        ('birthday', 'Birthday Offer'),
        ('seasonal', 'Seasonal Offer'),
        ('promotional', 'Promotional Offer'),
        ('other', 'Other'),
    ]
    occasion_type = models.CharField(max_length=20, choices=OCCASION_CHOICES, default='other')
    
    # Discount details
    discount_type = models.CharField(
        max_length=20,
        choices=[
            ('percentage', 'Percentage (%)'),
            ('fixed', 'Fixed Amount (₱)')
        ],
        default='percentage'
    )
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Linked rooms (which rooms this offer applies to)
    rooms = models.ManyToManyField(Room, related_name='special_offers', blank=True)
    
    # Validity period
    valid_from = models.DateField()
    valid_until = models.DateField()
    
    # Status
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('expired', 'Expired'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    date_created = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.offer_name} ({self.get_occasion_type_display()}) - {self.discount_value}{'%' if self.discount_type == 'percentage' else '₱'}"
    
    def get_applicable_rooms(self):
        """Return list of room names or 'All Rooms' if none specified"""
        if self.rooms.exists():
            return ", ".join([room.room_name for room in self.rooms.all()])
        return "All Rooms"
    
    class Meta:
        ordering = ['-date_created']

class LoginHistory(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='login_history')
    username = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    login_time = models.DateTimeField(auto_now_add=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    login_successful = models.BooleanField(default=True)
    session_duration = models.DurationField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)
    is_cleared = models.BooleanField(default=False)
    
    def __str__(self):
        status = "Success" if self.login_successful else "Failed"
        return f"{self.username} - {status} - {self.login_time.strftime('%Y-%m-%d %H:%M:%S')}"
    
    class Meta:
        ordering = ['-login_time']
        verbose_name = 'Login History'
        verbose_name_plural = 'Login Histories'

class AdditionalService(models.Model):
    """Track additional services/amenities added to bookings during guest stay"""
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='additional_services')
    
    # Service details
    service_name = models.CharField(max_length=200)
    service_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Tracking
    added_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='added_services')
    date_added = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.service_name} for Booking #{self.booking.id} - ₱{self.total_amount}"
    
    class Meta:
        ordering = ['-date_added']
        verbose_name = 'Additional Service'
        verbose_name_plural = 'Additional Services'

class FunctionHallPackage(models.Model):
    """Function Hall Package/Promo with rooms, food, and amenities"""
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    
    # Package Details
    package_name = models.CharField(max_length=200)
    package_price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    
    # Time Duration
    start_time = models.TimeField()
    end_time = models.TimeField()
    
    # Included Rooms (ManyToMany to select multiple rooms)
    included_rooms = models.ManyToManyField(Room, related_name='function_hall_packages', blank=True)
    
    # Food Package
    food_pax = models.PositiveIntegerField(default=0, help_text="Number of people the food package serves")
    
    # Pool Access
    pool_access_pax = models.PositiveIntegerField(default=0, help_text="Number of people with free pool access")
    
    # Additional Amenities (stored as comma-separated values)
    additional_amenities = models.TextField(blank=True, help_text="e.g., Free Karaoke, Free Banners")
    
    # Status
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('unavailable', 'Unavailable'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    
    # Tracking
    date_created = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.package_name} - ₱{self.package_price}"
    
    def get_time_duration(self):
        """Format the time duration for display"""
        return f"{self.start_time.strftime('%I:%M %p')} - {self.end_time.strftime('%I:%M %p')}"
    
    def get_included_rooms_display(self):
        """Get comma-separated list of included room names"""
        return ", ".join([room.room_name for room in self.included_rooms.all()])
    
    def get_amenities_list(self):
        """Get additional amenities as a list"""
        if self.additional_amenities:
            return [a.strip() for a in self.additional_amenities.split(',')]
        return []
    date_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.package_name} - ₱{self.package_price}"
    
    def get_time_duration(self):
        """Return formatted time duration"""
        return f"{self.start_time.strftime('%I:%M %p')} - {self.end_time.strftime('%I:%M %p')}"
    
    def get_included_rooms_display(self):
        """Return comma-separated list of included room names"""
        if self.included_rooms.exists():
            return ", ".join([room.room_name for room in self.included_rooms.all()])
        return "No rooms included"
    
    class Meta:
        ordering = ['-date_created']
        verbose_name = 'Function Hall Package'
        verbose_name_plural = 'Function Hall Packages'

class FunctionHallPackageImage(models.Model):
    """Images for function hall packages"""
    package = models.ForeignKey(FunctionHallPackage, related_name='package_images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='function_hall_packages/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.package.package_name}"
