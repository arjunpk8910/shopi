import json
import uuid
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from .models import ShopiUser, Product, Cart, CartItem, Wishlist, WishlistItem, Order, OrderItem
from .services import (
    get_current_user,
    get_or_create_cart,
    serialize_cart,
    get_user_wishlist,
    serialize_wishlist,
    resolve_product,
    GUEST_COOKIE_NAME,
)


def api_response(data, status=200, guest_token=None):
    resp = JsonResponse(data, status=status)
    resp['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp['Pragma'] = 'no-cache'
    resp['Expires'] = '0'
    if guest_token:
        resp.set_cookie(
            GUEST_COOKIE_NAME,
            str(guest_token),
            httponly=True,
            samesite='Lax',
            max_age=60 * 60 * 24 * 30,
        )
    return resp


def parse_request_data(request):
    if request.body:
        try:
            return json.loads(request.body.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            pass
    return request.POST.dict()


# -------------------------------------------------------------------------
# Cart API Routes
# -------------------------------------------------------------------------

@require_http_methods(["GET"])
def cart_detail(request):
    """
    GET /api/cart/
    Returns current user's or guest's cart. Keyed strictly by verified server session or HTTP-only guest token.
    """
    cart, token = get_or_create_cart(request)
    data = serialize_cart(cart)
    data['authenticated'] = bool(get_current_user(request))
    return api_response(data, guest_token=token)


@require_http_methods(["POST"])
def cart_add(request):
    """
    POST /api/cart/items/
    Adds an item to the current server-side cart.
    """
    payload = parse_request_data(request)
    product_ref = payload.get('product_id') or payload.get('id') or payload.get('slug')
    qty = int(payload.get('qty') or payload.get('quantity') or 1)
    variant = payload.get('color') or payload.get('variant') or 'Standard'

    if qty <= 0:
        return api_response({'error': 'Quantity must be greater than zero'}, status=400)

    product = resolve_product(product_ref)
    if not product:
        return api_response({'error': 'Product not found'}, status=404)

    cart, token = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': qty, 'variant': variant}
    )
    if not created:
        item.quantity += qty
        if variant:
            item.variant = variant
        item.save(update_fields=['quantity', 'variant'])

    data = serialize_cart(cart)
    data['message'] = f"{product.name} added to cart"
    return api_response(data, status=201 if created else 200, guest_token=token)


@require_http_methods(["PATCH", "PUT", "POST"])
def cart_item_update(request, item_id):
    """
    PATCH /api/cart/items/<item_id>/
    Updates an item's quantity.
    MUST return 404 if item does not belong to the current cart.
    """
    cart, token = get_or_create_cart(request, create_guest_if_needed=False)
    if not cart:
        return api_response({'error': 'Cart not found'}, status=404)

    try:
        val_uuid = uuid.UUID(str(item_id))
    except (ValueError, TypeError):
        return api_response({'error': 'Invalid item ID'}, status=404)

    # Scoped strictly to current cart!
    item = CartItem.objects.filter(cart=cart, id=val_uuid).first()
    if not item:
        return api_response({'error': 'Cart item not found'}, status=404)

    payload = parse_request_data(request)
    qty = payload.get('qty')
    if qty is None:
        qty = payload.get('quantity')

    try:
        qty = int(qty)
    except (TypeError, ValueError):
        return api_response({'error': 'Invalid quantity'}, status=400)

    if qty <= 0:
        item.delete()
    else:
        item.quantity = qty
        item.save(update_fields=['quantity'])

    return api_response(serialize_cart(cart))


@require_http_methods(["DELETE", "POST"])
def cart_item_delete(request, item_id):
    """
    DELETE /api/cart/items/<item_id>/
    Removes an item from the current cart.
    MUST return 404 if item does not belong to the current cart.
    """
    cart, _ = get_or_create_cart(request, create_guest_if_needed=False)
    if not cart:
        return api_response({'error': 'Cart not found'}, status=404)

    try:
        val_uuid = uuid.UUID(str(item_id))
    except (ValueError, TypeError):
        return api_response({'error': 'Invalid item ID'}, status=404)

    # Scoped strictly to current cart!
    item = CartItem.objects.filter(cart=cart, id=val_uuid).first()
    if not item:
        return api_response({'error': 'Cart item not found'}, status=404)

    item.delete()
    return api_response(serialize_cart(cart))


@require_http_methods(["POST"])
def cart_clear(request):
    """
    POST /api/cart/clear/
    Empties current cart.
    """
    cart, _ = get_or_create_cart(request, create_guest_if_needed=False)
    if cart:
        cart.items.all().delete()
    return api_response(serialize_cart(cart))


# -------------------------------------------------------------------------
# Wishlist API Routes
# -------------------------------------------------------------------------

@require_http_methods(["GET"])
def wishlist_detail(request):
    """
    GET /api/wishlist/
    Returns authenticated user's wishlist.
    """
    user = get_current_user(request)
    if not user:
        return api_response({'items': [], 'count': 0, 'authenticated': False})

    wishlist = get_user_wishlist(user)
    data = serialize_wishlist(wishlist)
    data['authenticated'] = True
    return api_response(data)


@require_http_methods(["POST"])
def wishlist_toggle(request):
    """
    POST /api/wishlist/toggle/
    Toggles a product in the authenticated user's wishlist.
    """
    user = get_current_user(request)
    if not user:
        return api_response({'error': 'Please sign in to save items to your wishlist'}, status=401)

    payload = parse_request_data(request)
    product_ref = payload.get('product_id') or payload.get('id') or payload.get('slug')
    product = resolve_product(product_ref)
    if not product:
        return api_response({'error': 'Product not found'}, status=404)

    wishlist = get_user_wishlist(user)
    existing = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()
    if existing:
        existing.delete()
        added = False
    else:
        WishlistItem.objects.create(wishlist=wishlist, product=product)
        added = True

    data = serialize_wishlist(wishlist)
    data['added'] = added
    data['product_id'] = str(product.id)
    return api_response(data)


@require_http_methods(["DELETE", "POST"])
def wishlist_item_delete(request, item_id):
    """
    DELETE /api/wishlist/items/<item_id>/
    Removes item from authenticated user's wishlist.
    MUST return 404 if item does not belong to current user.
    """
    user = get_current_user(request)
    if not user:
        return api_response({'error': 'Authentication required'}, status=401)

    wishlist = get_user_wishlist(user, create=False)
    if not wishlist:
        return api_response({'error': 'Wishlist not found'}, status=404)

    item = None
    try:
        val_uuid = uuid.UUID(str(item_id))
        item = WishlistItem.objects.filter(wishlist=wishlist, id=val_uuid).first()
    except (ValueError, TypeError):
        pass

    if not item:
        # Also check product reference
        product = resolve_product(item_id)
        if product:
            item = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()

    # Scoped strictly to current user's wishlist!
    if not item:
        return api_response({'error': 'Wishlist item not found'}, status=404)

    item.delete()
    return api_response(serialize_wishlist(wishlist))


# -------------------------------------------------------------------------
# Orders API Routes
# -------------------------------------------------------------------------

@require_http_methods(["GET"])
def orders_list(request):
    """
    GET /api/orders/
    Lists current user's orders.
    """
    user = get_current_user(request)
    if not user:
        return api_response({'error': 'Authentication required'}, status=401)

    orders = Order.objects.filter(user=user).order_by('-placed_at').prefetch_related('items')
    out = []
    for o in orders:
        items_data = [
            {
                'id': str(oi.id),
                'product_name': oi.product_name_snapshot,
                'unit_price': oi.unit_price_minor / 100.0,
                'quantity': oi.quantity,
                'line_total': (oi.unit_price_minor * oi.quantity) / 100.0,
            }
            for oi in o.items.all()
        ]
        out.append({
            'id': str(o.id),
            'status': o.status,
            'total': o.total,
            'currency': o.currency,
            'placed_at': o.placed_at.isoformat(),
            'items': items_data,
        })
    return api_response({'orders': out})


@require_http_methods(["GET"])
def order_detail(request, order_id):
    """
    GET /api/orders/<order_id>/
    MUST return 404 if order belongs to another user!
    """
    user = get_current_user(request)
    if not user:
        return api_response({'error': 'Authentication required'}, status=401)

    try:
        val_uuid = uuid.UUID(str(order_id))
    except (ValueError, TypeError):
        return api_response({'error': 'Invalid order ID'}, status=404)

    # Scoped strictly to current user!
    order = Order.objects.filter(user=user, id=val_uuid).prefetch_related('items').first()
    if not order:
        return api_response({'error': 'Order not found'}, status=404)

    items_data = [
        {
            'id': str(oi.id),
            'product_name': oi.product_name_snapshot,
            'unit_price': oi.unit_price_minor / 100.0,
            'quantity': oi.quantity,
            'line_total': (oi.unit_price_minor * oi.quantity) / 100.0,
        }
        for oi in order.items.all()
    ]
    return api_response({
        'id': str(order.id),
        'status': order.status,
        'total': order.total,
        'currency': order.currency,
        'shipping_address': order.shipping_address,
        'placed_at': order.placed_at.isoformat(),
        'items': items_data,
    })


@require_http_methods(["POST"])
def checkout(request):
    """
    POST /api/orders/create/ (or /api/checkout/)
    Converts current user's cart into an Order, clears the cart.
    """
    user = get_current_user(request)
    if not user:
        return api_response({'error': 'Please sign in to complete checkout'}, status=401)

    cart, _ = get_or_create_cart(request, create_guest_if_needed=False)
    if not cart or cart.items.count() == 0:
        return api_response({'error': 'Your cart is empty'}, status=400)

    payload = parse_request_data(request)
    shipping_addr = payload.get('shipping_address') or {
        'recipient': user.username,
        'address': 'Default Address',
    }

    subtotal_cents = cart.subtotal_minor
    shipping_cents = 0 if (subtotal_cents >= 10000 or subtotal_cents == 0) else 1200
    total_cents = subtotal_cents + shipping_cents

    with transaction.atomic():
        order = Order.objects.create(
            user=user,
            status='processing',
            total_minor=total_cents,
            currency='USD',
            shipping_address=shipping_addr,
        )

        for c_item in cart.items.select_related('product').all():
            OrderItem.objects.create(
                order=order,
                product=c_item.product,
                product_name_snapshot=c_item.product.name,
                unit_price_minor=c_item.product.price_minor,
                quantity=c_item.quantity,
            )

        cart.items.all().delete()

    return api_response({
        'order_id': str(order.id),
        'status': order.status,
        'total': order.total,
        'message': 'Order placed successfully',
    }, status=201)


@require_http_methods(["GET"])
def auth_status(request):
    """
    GET /api/auth/status/
    Returns current authentication identity.
    """
    user = get_current_user(request)
    return api_response({
        'authenticated': bool(user),
        'user_id': str(user.id) if user else None,
        'username': user.username if user else None,
        'email': user.email if user else None,
    })
