from django import template
from django.template.defaultfilters import safe
import json
from datetime import date

register = template.Library()

@register.filter(name='get_item')
def get_item(dictionary, key):
    """Get an item from a dictionary safely and return it as a JSON string."""
    value = dictionary.get(str(key), [])
    return safe(json.dumps(value))

@register.filter
def nights_between(arrival, departure):
    """
    Returns the number of nights between two dates (departure - arrival).
    """
    if not arrival or not departure:
        return ''
    try:
        return (departure - arrival).days
    except Exception:
        return ''

@register.filter
def divide(value, arg):
    """Divide value by arg. Returns 0 if division by zero or invalid input."""
    try:
        value = float(value)
        arg = float(arg)
        if arg == 0:
            return 0
        return value / arg
    except (ValueError, TypeError, ZeroDivisionError):
        return 0