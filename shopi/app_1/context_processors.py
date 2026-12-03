from django.db.models import Sum
from .models import CartItem, WishlistItem
from .services import get_current_user


def user_context(request):
    """
    Makes `current_user`, `shopi_username`, `cart_count`, and `wishlist_count`
    available in all templates, strictly scoped to the verified server session.
    Returns 0 for both counts when no user is signed in.
    """
    user = get_current_user(request)
    if user:
        cart_count = (
            CartItem.objects.filter(cart__user=user).aggregate(total=Sum('quantity'))['total']
            or 0
        )
        wishlist_count = WishlistItem.objects.filter(wishlist__user=user).count()
        username = user.username
    else:
        cart_count = 0
        wishlist_count = 0
        username = None

    return {
        'current_user': user,
        'shopi_username': username,
        'cart_count': cart_count,
        'wishlist_count': wishlist_count,
    }
