from django.contrib.auth import logout
from django.shortcuts import redirect
from main.models import CustomUser


class AdminAccessMiddleware:
    """
    Middleware to prevent CustomUser from accessing Django admin.
    Logs out CustomUser and redirects to admin login page.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if accessing admin area (exclude login and static/jsi18n paths)
        if request.path.startswith('/admin/'):
            # Allow login page and Django admin static resources
            if (request.path.startswith('/admin/login/') or 
                request.path.startswith('/admin/jsi18n/') or
                request.path.startswith('/admin/logout/')):
                return self.get_response(request)
            
            # Check if user is authenticated
            if request.user.is_authenticated:
                # Explicitly check if this is a CustomUser instance
                if isinstance(request.user, CustomUser):
                    # This is a CustomUser - logout and redirect to admin login
                    logout(request)
                    return redirect('/admin/login/')
        
        response = self.get_response(request)
        return response
