from .models import RestaurantProfile


def restaurant_context(request):
    """Make RestaurantProfile available across customer and manager templates."""
    profile = None
    try:
        profile = RestaurantProfile.objects.first()
    except Exception:
        pass

    return {
        'restaurant_profile': profile,
    }
