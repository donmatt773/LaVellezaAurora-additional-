from django.urls import path
from . import views
from .views import book_room
from main import views as main_views

urlpatterns = [
    path('rooms/', views.rooms_view, name='rooms'),
    path('offers/', views.offers_view, name='offers'),
    path('book-room/', book_room, name='book_room'),
    path('book-package/', views.book_package, name='book_package'),
    path('dashboard/', main_views.dashboard_view, name='dashboard'),
    path('accept-booking/', views.accept_booking, name='accept_booking'),
    path('accept-package-booking/', views.accept_package_booking, name='accept_package_booking'),
    path('extend-booking/', views.extend_booking, name='extend_booking'),
    path('complete-booking/', views.complete_booking, name='complete_booking'),
    path('add-additional-services/', views.add_additional_services, name='add_additional_services'),
    path('create-function-hall-package/', views.create_function_hall_package, name='create_function_hall_package'),
    path('api/get-package/<uuid:package_uuid>/', views.get_package, name='get_package'),
    path('update-package/<uuid:package_uuid>/', views.update_package, name='update_package'),
    path('delete-package/<uuid:package_uuid>/', views.delete_package, name='delete_package'),
    path('mark-customer-arrived/', views.mark_customer_arrived, name='mark_customer_arrived'),
    path('mark-package-customer-arrived/', views.mark_package_customer_arrived, name='mark_package_customer_arrived'),
    path('mark-no-show/', views.mark_no_show, name='mark_no_show'),
    path('mark-package-no-show/', views.mark_package_no_show, name='mark_package_no_show'),
    path('get-cancelled-bookings/', views.get_cancelled_bookings, name='get_cancelled_bookings'),
    path('restore-cancelled-booking/', views.restore_cancelled_booking, name='restore_cancelled_booking'),
    path('soft-delete-booking/', views.soft_delete_booking, name='soft_delete_booking'),
    path('get-new-requests/', views.get_new_requests, name='get_new_requests'),
    path('mark-notifications-seen/', views.mark_notifications_seen, name='mark_notifications_seen'),
    path('api/room-bookings/', views.room_bookings_api, name='room_bookings_api'),
    path('api/all-bookings/', views.all_bookings_api, name='all_bookings_api'),
    path('add-special-offer/', views.add_special_offer, name='add_special_offer'),
    path('edit-special-offer/', views.edit_special_offer, name='edit_special_offer'),
    path('delete-special-offer/', views.delete_special_offer, name='delete_special_offer'),
    path('api/get-special-offer/<uuid:offer_uuid>/', views.get_special_offer, name='get_special_offer'),
    path('archive-login-records/', views.archive_login_records, name='archive_login_records'),
    path('unarchive-login-records/', views.unarchive_login_records, name='unarchive_login_records'),
    path('clear-archived-login-records/', views.clear_archived_login_records, name='clear_archived_login_records'),
    path('deny-booking/', views.deny_booking, name='deny_booking'),
    path('deny-package-booking/', views.deny_package_booking, name='deny_package_booking'),
    path('complete-package-booking/', views.complete_package_booking, name='complete_package_booking'),
    # Session management
    path('keep-alive/', views.keep_alive, name='keep_alive'),
    path('check-session/', views.check_session, name='check_session'),
    # Package services
    path('api/get-package-booking/<uuid:package_uuid>/', views.get_package_booking_details, name='get_package_booking_details'),
    path('add-package-services/', views.add_package_services, name='add_package_services'),
    # User Management
    path('add-user/', views.add_user, name='add_user'),
    path('delete-user/<uuid:user_uuid>/', views.delete_user, name='delete_user'),
]