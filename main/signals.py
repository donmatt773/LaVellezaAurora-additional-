from django.db.models.signals import post_delete, post_save, m2m_changed
from django.dispatch import receiver
from .models import RoomImage, SpecialOffer
import os

@receiver(post_delete, sender=RoomImage)
def delete_room_image_file(sender, instance, **kwargs):
    if instance.image:
        try:
            # Check if using Cloudinary storage
            if hasattr(instance.image.storage, 'cloudinary'):
                # Cloudinary handles deletion automatically
                instance.image.delete(save=False)
            elif hasattr(instance.image, 'path'):
                # Local file storage
                if os.path.isfile(instance.image.path):
                    os.remove(instance.image.path)
        except Exception:
            pass

@receiver(post_save, sender=SpecialOffer)
def special_offer_updated(sender, instance, created, **kwargs):
    """Send WebSocket notification when special offer is created or updated"""
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    from datetime import date
    from decimal import Decimal
    
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        # Get all rooms with their updated pricing
        from .models import Room
        rooms_data = []
        
        # Check if offer is currently active
        today = date.today()
        is_active = (
            instance.status == 'active' and 
            instance.valid_from <= today <= instance.valid_until
        )
        
        # Get all rooms (either specific rooms or all rooms if none specified)
        if instance.rooms.exists():
            affected_rooms = instance.rooms.all()
        else:
            affected_rooms = Room.objects.all()
        
        for room in affected_rooms:
            # Calculate pricing
            has_offer = False
            discounted_price = room.price
            offer_name = ""
            
            if is_active:
                # Calculate discount
                if instance.discount_type == 'percentage':
                    discount_amount = room.price * (instance.discount_value / Decimal('100'))
                    discounted_price = room.price - discount_amount
                else:  # fixed
                    discounted_price = room.price - instance.discount_value
                
                # Ensure price doesn't go negative
                if discounted_price < 0:
                    discounted_price = Decimal('0')
                
                has_offer = True
                offer_name = instance.offer_name
            
            rooms_data.append({
                'uuid': str(room.uuid),
                'has_offer': has_offer,
                'original_price': str(room.price),
                'discounted_price': str(discounted_price),
                'offer_name': offer_name,
            })
        
        # Send WebSocket message
        async_to_sync(channel_layer.group_send)('rooms_updates', {
            'type': 'special_offer_update',
            'message': {
                'type': 'special_offer_updated',
                'rooms': rooms_data,
            }
        })
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to send special offer WebSocket notification: {e}")

@receiver(m2m_changed, sender=SpecialOffer.rooms.through)
def special_offer_rooms_changed(sender, instance, action, **kwargs):
    """Send WebSocket notification when rooms are added/removed from special offer"""
    if action in ['post_add', 'post_remove', 'post_clear']:
        # Trigger the same update as post_save
        special_offer_updated(SpecialOffer, instance, False, **kwargs)
