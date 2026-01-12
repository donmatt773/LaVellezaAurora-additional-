from django import template

register = template.Library()

AMENITY_ICONS = {
    'wifi': '📶',
    'wi-fi': '📶',
    'internet': '📶',
    'tv': '📺',
    'television': '📺',
    'aircon': '❄️',
    'air conditioning': '❄️',
    'parking': '🚗',
    'pool': '🏊',
    'swimming pool': '🏊',
    'breakfast': '🍳',
    'restaurant': '🍽️',
    'bar': '🍸',
    'spa': '💆',
    'gym': '🏋️',
    'fitness': '🏋️',
    'pet': '🐾',
    'pet friendly': '🐾',
    'room service': '🛎️',
    'console': '🎮',
    'towel': '🧺',
    'shampoo': '🧴',
    'speaker': '🔊',
    'coffee': '☕',
    'soap': '🧼',
}

@register.filter
def amenity_icon(amenity):
    key = amenity.strip().lower()
    for k, icon in AMENITY_ICONS.items():
        if k in key:
            return icon
    return '🏨'