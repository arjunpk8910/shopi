import json
import urllib.parse
from .models import ShopiUser

def user_context(request):
    """
    Makes `current_user`, `shopi_username`, `cart_count`, and `wishlist_count`
    available in all templates.
    """
    username = request.session.get('shopi_username')
    user = None
    if username:
        user = ShopiUser.objects.filter(username=username).first()

    # Calculate initial cart count from cookie
    cart_count = 0
    raw_cart = request.COOKIES.get('shopi_cart')
    if raw_cart:
        try:
            # Handle potential double-encoding or URL encoding
            decoded = urllib.parse.unquote(raw_cart)
            cart_data = json.loads(decoded)
            if isinstance(cart_data, list):
                cart_count = sum(int(item.get('qty', 1)) for item in cart_data if isinstance(item, dict))
        except Exception:
            cart_count = 0

    # Calculate initial wishlist count from cookie
    wishlist_count = 0
    raw_wishlist = request.COOKIES.get('shopi_wishlist')
    if raw_wishlist:
        try:
            decoded = urllib.parse.unquote(raw_wishlist)
            wishlist_data = json.loads(decoded)
            if isinstance(wishlist_data, list):
                wishlist_count = len(wishlist_data)
        except Exception:
            wishlist_count = 0

    return {
        'current_user': user,
        'shopi_username': username,
        'cart_count': cart_count,
        'wishlist_count': wishlist_count,
    }
