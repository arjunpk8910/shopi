import json
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import make_password, check_password
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib import messages
from .models import ShopiUser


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
            ShopiUser.objects.create(
                username=username,
                email=email,
                password=make_password(password)
            )

            request.session['shopi_username'] = username
            messages.success(request, f'Welcome to Shopi, {username}! Your account has been created.')
            return redirect('account')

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
                is_valid = check_password(password, user.password)
                if not is_valid and user.password == password:
                    is_valid = True
                    user.password = make_password(password)
                    user.save(update_fields=['password'])

                if is_valid:
                    request.session['shopi_username'] = user.username
                    messages.success(request, f'Welcome back, {user.username}!')
                    return redirect('account')

            messages.error(request, 'Invalid username/email or password.')
            return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signin'})

    return render(request, 'log_in_or_sign_up.html', {'active_tab': 'signin'})


log_in_or_sign_up = auth_view


def logout_view(request):
    request.session.flush()
    messages.success(request, 'You have been logged out successfully.')
    return redirect('log_in_or_sign_up')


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
