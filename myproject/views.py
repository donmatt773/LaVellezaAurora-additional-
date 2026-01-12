from django.shortcuts import render
from main.models import Room

# ...existing code...

def rooms(request):
    rooms = Room.objects.all()
    for room in rooms:
        if room.amenities:
            room.amenities_list = [a.strip() for a in room.amenities.split(',') if a.strip()]
        else:
            room.amenities_list = []
    return render(request, 'rooms.html', {'rooms': rooms})

# ...existing code...