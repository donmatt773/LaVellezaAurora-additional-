from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponseRedirect
from django.urls import reverse
from main.models import Room, RoomImage, LoginHistory, CustomUser
from django.utils import timezone

def get_client_ip(request):
    """Get the client's IP address from the request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        
        # Get IP address and user agent
        ip_address = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]  # Limit length
        
        # Use Django's authenticate function with custom backend
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Use Django's login function to manage session properly
            login(request, user)
            
            # Ensure session is created before saving
            if not request.session.session_key:
                request.session.create()
            
            # Record successful login
            LoginHistory.objects.create(
                username=user.username,
                email=user.email,
                session_key=request.session.session_key,
                ip_address=ip_address,
                user_agent=user_agent,
                login_successful=True
            )
            
            return HttpResponseRedirect(reverse('dashboard'))
        else:
            # Ensure session exists for failed attempts
            if not request.session.session_key:
                request.session.create()
            
            # Record failed login attempt
            LoginHistory.objects.create(
                username=username,
                email='',
                session_key=request.session.session_key,
                ip_address=ip_address,
                user_agent=user_agent,
                login_successful=False
            )
            return render(request, 'login.html', {'error': 'Invalid credentials'})
    
    return render(request, 'login.html')

@login_required
def dashboard_view(request):
    rooms = Room.objects.all()
    room_images_data = {}
    for room in rooms:
        images = room.room_images.all()
        room_images_data[room.room_id] = [img.image.url for img in images]
    
    # Get login history records for the Login Report tab
    login_records = LoginHistory.objects.filter(login_successful=True).order_by('-login_time')
    
    context = {
        'rooms': rooms,
        'room_images_data': room_images_data,
        'login_records': login_records,
    }
    return render(request, 'dashboard.html', context)

def logout_view(request):
    # Record logout time before logging out
    if request.user.is_authenticated:
        session_key = request.session.session_key
        if session_key:
            try:
                # Find the most recent login record for this session
                login_record = LoginHistory.objects.filter(
                    session_key=session_key,
                    logout_time__isnull=True,
                    login_successful=True
                ).first()
                
                if login_record:
                    logout_time = timezone.now()
                    login_record.logout_time = logout_time
                    # Calculate session duration
                    login_record.session_duration = logout_time - login_record.login_time
                    login_record.save()
            except Exception as e:
                # Log error but don't prevent logout
                pass
    
    logout(request)
    return redirect('login')