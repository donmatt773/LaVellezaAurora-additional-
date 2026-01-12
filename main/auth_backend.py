from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.models import User
from main.models import CustomUser


class CustomUserBackend(BaseBackend):
    """
    Custom authentication backend for CustomUser model.
    Allows Django's login() function to work with CustomUser.
    Also supports Django's built-in User model (for superusers).
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Authenticate a user with username and password.
        Checks both CustomUser and Django's built-in User model.
        For admin access, prioritize Django User over CustomUser.
        """
        if not username or not password:
            return None
        
        # Check if this is an admin login attempt
        is_admin_request = request and request.path.startswith('/admin/') if request else False
        
        # For admin requests, try Django User FIRST (superuser)
        if is_admin_request:
            try:
                user = User.objects.get(username=username, is_active=True)
                if user.check_password(password):
                    user.backend = 'main.auth_backend.CustomUserBackend'
                    return user
            except User.DoesNotExist:
                pass
        
        # For non-admin requests, try CustomUser first
        try:
            # Try exact match first, then case-insensitive
            try:
                user = CustomUser.objects.get(username=username, is_active=True)
            except CustomUser.DoesNotExist:
                # Try case-insensitive match
                user = CustomUser.objects.get(username__iexact=username, is_active=True)
            
            if user.check_password(password):
                # Add backend attribute so Django knows which backend authenticated the user
                user.backend = 'main.auth_backend.CustomUserBackend'
                return user
        except CustomUser.DoesNotExist:
            pass
        
        # Fallback: try Django's built-in User model (for superusers created with createsuperuser)
        if not is_admin_request:
            try:
                user = User.objects.get(username=username, is_active=True)
                if user.check_password(password):
                    user.backend = 'main.auth_backend.CustomUserBackend'
                    return user
            except User.DoesNotExist:
                pass
        
        return None
    
    def get_user(self, user_id):
        """
        Get a user by their ID.
        Checks both CustomUser and Django's built-in User model.
        Try Django User first (for admin), then CustomUser.
        """
        # Try Django's User FIRST (for admin access)
        try:
            return User.objects.get(pk=user_id, is_active=True)
        except User.DoesNotExist:
            pass
        
        # Fallback to CustomUser
        try:
            return CustomUser.objects.get(pk=user_id, is_active=True)
        except CustomUser.DoesNotExist:
            pass
        
        return None
