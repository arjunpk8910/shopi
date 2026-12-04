import json
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.hashers import make_password, check_password
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib import messages
from .models import ShopiUser, Subscriber
from .services import merge_guest_cart_into_user, GUEST_COOKIE_NAME


def home(request):
    return render(request, 'home.html')


def account(request):
    username = request.session.get('shopi_username')
    if not username:
        messages.info(request, 'Please sign in to access your account.')
        return redirect('log_in_or_sign_up')

    user = ShopiUser.objects.filter(username=username).first()
    if not user:
        request.session.flush()
        messages.error(request, 'User account not found. Please log in again.')
        return redirect('log_in_or_sign_up')

    return render(request, 'account.html', {'user': user})


dashboard_view = account


def cart(request):
    return render(request, 'cart.html')


def wishlist(request):
    return render(request, 'wishlist.html')


def auth_view(request):
    if request.session.get('shopi_username'):
        return redirect('account')

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if not form_type:
            if 'email' in request.POST:
                form_type = 'signup'
            else:
                form_type = 'signin'

        # --- SIGN UP: REGISTER NEW CUSTOMER IN MYSQL shopi_users ---
        if form_type == 'signup':
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip().lower()
            password = request.POST.get('password', '')

            if not username or not email or not password:
                messages.error(request, 'All fields are required.')
                return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signup'})

            if len(password) < 6:
                messages.error(request, 'Password must be at least 6 characters.')
                return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signup'})

            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, 'Please enter a valid email address.')
                return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signup'})

            if ShopiUser.objects.filter(username__iexact=username).exists():
                messages.error(request, 'Username already exists. Please choose a different one.')
                return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signup'})

            if ShopiUser.objects.filter(email__iexact=email).exists():
                messages.error(request, 'Email is already registered. Please sign in instead.')
                return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signup'})

            # Insert into MySQL shopi_users
            new_user = ShopiUser.objects.create(
                username=username,
                email=email,
                password_hash=make_password(password)
            )

            request.session['shopi_user_id'] = str(new_user.id)
            request.session['shopi_username'] = new_user.username

            guest_token = request.COOKIES.get(GUEST_COOKIE_NAME)
            if guest_token:
                merge_guest_cart_into_user(new_user, guest_token)

            messages.success(request, f'Welcome to Shopi, {username}! Your account has been created.')
            response = redirect('account')
            if guest_token:
                response.delete_cookie(GUEST_COOKIE_NAME)
            return response

        # --- SIGN IN: VERIFY EXISTING CUSTOMER AGAINST MYSQL shopi_users ---
        elif form_type == 'signin':
            login_input = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')

            if not login_input or not password:
                messages.error(request, 'Please enter your username/email and password.')
                return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signin'})

            if '@' in login_input:
                user = ShopiUser.objects.filter(email__iexact=login_input).first()
            else:
                user = ShopiUser.objects.filter(username__iexact=login_input).first()

            if user:
                is_valid = check_password(password, user.password_hash)
                if not is_valid and user.password_hash == password:
                    is_valid = True
                    user.password_hash = make_password(password)
                    user.save(update_fields=['password_hash'])

                if is_valid:
                    request.session['shopi_user_id'] = str(user.id)
                    request.session['shopi_username'] = user.username

                    guest_token = request.COOKIES.get(GUEST_COOKIE_NAME)
                    if guest_token:
                        merge_guest_cart_into_user(user, guest_token)

                    messages.success(request, f'Welcome back, {user.username}!')
                    response = redirect('account')
                    if guest_token:
                        response.delete_cookie(GUEST_COOKIE_NAME)
                    return response

            messages.error(request, 'Invalid username/email or password.')
            return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signin'})

    return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signin'})


log_in_or_sign_up = auth_view


def logout_view(request):
    request.session.flush()
    messages.success(request, 'You have been logged out successfully.')
    response = redirect('log_in_or_sign_up')
    response.delete_cookie(GUEST_COOKIE_NAME)
    response.delete_cookie('shopi_cart')
    response.delete_cookie('shopi_wishlist')
    response.set_cookie('shopi_logged_out', '1', max_age=10)
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


def Wireless_Headphones(request):
    return render(request, 'product/Wireless_Headphones.html')


def Classic_Sneakers(request):
    return render(request, 'product/Classic-Sneakers.html')


def Leather_Backpack(request):
    return render(request, 'product/Leather-Backpack.html')


def Gaming_Mouse(request):
    return render(request, 'product/Logitech-Gaming-Mouse.html')


def gaming_keyboard(request):
    return render(request, 'product/gaming-keyboard.html')


@require_POST
def subscribe_newsletter(request):
    """
    Handles DISPATCH newsletter subscriptions, validating and normalizing emails
    before storing them in the `subscribers` table.
    """
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or (
        request.content_type and 'application/json' in request.content_type
    )

    email = ''
    if request.content_type and 'application/json' in request.content_type:
        try:
            payload = json.loads(request.body.decode('utf-8') or '{}')
            email = payload.get('email', '')
        except (ValueError, UnicodeDecodeError):
            email = ''
    else:
        email = request.POST.get('email', '')

    email = str(email).strip().lower()

    if not email:
        msg = 'Please enter an email address.'
        if is_ajax:
            return JsonResponse({'ok': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect(request.META.get('HTTP_REFERER') or 'home')

    try:
        validate_email(email)
    except ValidationError:
        msg = 'Please enter a valid email address.'
        if is_ajax:
            return JsonResponse({'ok': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect(request.META.get('HTTP_REFERER') or 'home')

    existing = Subscriber.objects.filter(email__iexact=email).first()
    if existing:
        if not existing.is_active:
            existing.is_active = True
            existing.save(update_fields=['is_active'])
            msg = 'Welcome back — your Shopi Dispatch subscription is active.'
            if is_ajax:
                return JsonResponse({'ok': True, 'message': msg}, status=200)
            messages.success(request, msg)
            return redirect(request.META.get('HTTP_REFERER') or 'home')

        msg = 'This email is already subscribed to Shopi Dispatch.'
        if is_ajax:
            return JsonResponse({'ok': False, 'duplicate': True, 'message': msg}, status=409)
        messages.info(request, msg)
        return redirect(request.META.get('HTTP_REFERER') or 'home')

    Subscriber.objects.create(email=email)
    msg = 'Subscribed to Shopi Dispatch.'
    if is_ajax:
        return JsonResponse({'ok': True, 'message': msg}, status=201)
    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER') or 'home')


def custom_404_view(request, exception=None):
    return render(request, '404.html', status=404)
