import uuid
from django.db import transaction
from django.http import Http404
from .models import ShopiUser, Product, Cart, CartItem, Wishlist, WishlistItem, Order, OrderItem


GUEST_COOKIE_NAME = 'shopi_guest_token'


def get_current_user(request):
    """
    Returns the authenticated ShopiUser from the verified server session.
    Never relies on request body or user-supplied parameters.
    """
    user_id = request.session.get('shopi_user_id')
    if user_id:
        try:
            return ShopiUser.objects.filter(id=user_id).first()
        except Exception:
            pass

    username = request.session.get('shopi_username')
    if username:
        user = ShopiUser.objects.filter(username=username).first()
        if user:
            # Sync user_id into session
            request.session['shopi_user_id'] = str(user.id)
            return user
    return None


def get_guest_token(request):
    """
    Extracts validated guest token from HTTP-only cookie.
    """
    raw_token = request.COOKIES.get(GUEST_COOKIE_NAME)
    if raw_token:
        try:
            return str(uuid.UUID(str(raw_token)))
        except (ValueError, TypeError, AttributeError):
            return None
    return None


def get_or_create_cart(request, create_guest_if_needed=True):
    """
    Returns (cart, new_guest_token_to_set).
    If user is authenticated, returns user's cart.
    If not, returns server-side cart keyed by HTTP-only guest_token.
    """
    user = get_current_user(request)
    if user:
        cart, _ = Cart.objects.get_or_create(user=user)
        return cart, None

    token = get_guest_token(request)
    if token:
        cart = Cart.objects.filter(guest_token=token).first()
        if cart:
            return cart, None

    if not create_guest_if_needed:
        return None, None

    new_token = uuid.uuid4()
    cart = Cart.objects.create(guest_token=new_token)
    return cart, str(new_token)


def merge_guest_cart_into_user(user, guest_token_str):
    """
    Merges any items from guest cart into user's cart on login, then deletes guest cart.
    """
    if not guest_token_str or not user:
        return

    try:
        token = uuid.UUID(str(guest_token_str))
    except (ValueError, TypeError, AttributeError):
        return

    with transaction.atomic():
        guest_cart = Cart.objects.filter(guest_token=token).first()
        if not guest_cart:
            return

        user_cart, _ = Cart.objects.get_or_create(user=user)

        for g_item in guest_cart.items.select_related('product').all():
            existing = CartItem.objects.filter(cart=user_cart, product=g_item.product).first()
            if existing:
                existing.quantity += g_item.quantity
                existing.save(update_fields=['quantity'])
            else:
                g_item.cart = user_cart
                g_item.save(update_fields=['cart'])

        guest_cart.delete()


def serialize_cart(cart):
    if not cart:
        return {
            'items': [],
            'count': 0,
            'unique_count': 0,
            'subtotal': 0.00,
            'shipping': 0.00,
            'total': 0.00,
            'free_shipping_eligible': False,
        }

    items = []
    subtotal_cents = 0
    total_qty = 0

    for item in cart.items.select_related('product').order_by('added_at'):
        p = item.product
        line_total_cents = item.quantity * p.price_minor
        subtotal_cents += line_total_cents
        total_qty += item.quantity
        items.append({
            'id': str(item.id),
            'product_id': str(p.id),
            'slug': p.slug,
            'name': p.name,
            'price': p.price,
            'price_minor': p.price_minor,
            'image': p.image,
            'color': item.variant,
            'url': p.url,
            'qty': item.quantity,
            'line_total': round(line_total_cents / 100.0, 2),
        })

    subtotal = round(subtotal_cents / 100.0, 2)
    shipping = 12.00 if (total_qty > 0 and subtotal < 100.0) else 0.00
    total = round(subtotal + shipping, 2)
    free_shipping = (subtotal >= 100.0 and total_qty > 0)

    return {
        'items': items,
        'count': total_qty,
        'unique_count': len(items),
        'subtotal': subtotal,
        'shipping': shipping,
        'total': total,
        'free_shipping_eligible': free_shipping,
    }


def get_user_wishlist(user, create=True):
    if not user:
        return None
    if create:
        wishlist, _ = Wishlist.objects.get_or_create(user=user)
        return wishlist
    return Wishlist.objects.filter(user=user).first()


def serialize_wishlist(wishlist):
    if not wishlist:
        return {'items': [], 'count': 0}

    items = []
    for item in wishlist.items.select_related('product').order_by('added_at'):
        p = item.product
        items.append({
            'id': str(item.id),
            'product_id': str(p.id),
            'slug': p.slug,
            'name': p.name,
            'price': p.price,
            'image': p.image,
            'category': p.category,
            'url': p.url,
        })
    return {
        'items': items,
        'count': len(items),
    }


def resolve_product(product_ref):
    """
    Finds product by UUID or slug or name.
    """
    if not product_ref:
        return None
    try:
        val_uuid = uuid.UUID(str(product_ref))
        p = Product.objects.filter(id=val_uuid).first()
        if p:
            return p
    except (ValueError, TypeError, AttributeError):
        pass

    ref_str = str(product_ref).strip()
    p = Product.objects.filter(slug=ref_str).first()
    if p:
        return p
    return Product.objects.filter(name__iexact=ref_str).first()
