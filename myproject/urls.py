"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, include
from django.shortcuts import render, redirect
from accounts.views import login_view, dashboard_view, logout_view
from main import views as main_views
from main.admin import admin_site  # Import custom admin site
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', main_views.landing_page, name='landing'),
    path('admin/', admin_site.urls),  # Use custom admin site
    path('login/', login_view, name='login'),
    path('dashboard/', main_views.dashboard_view, name='dashboard'),
    path('logout/', logout_view, name='logout'),
    path('create_room/', main_views.create_room, name='create_room'),
    path('update_room/<uuid:room_uuid>/', main_views.update_room, name='update_room'),
    path('delete_room/<uuid:room_uuid>/', main_views.delete_room, name='delete_room'),
    path('rooms/', main_views.rooms_view, name='rooms'),
    path('', include('main.urls')),  # Include main app URLs
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
