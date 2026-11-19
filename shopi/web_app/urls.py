"""
URL configuration for web_app project.
"""
from django.contrib import admin
from django.urls import path
from app_1 import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),
    path('home/', views.home, name='root_home'),
    path('admin/', admin.site.urls),
    path('account/', views.account, name='account'),
    path('dashboard/', views.account, name='dashboard'),
    path('Log_In-or-Sign_Up/', views.auth_view, name='log_in_or_sign_up'),
    path('auth/', views.auth_view, name='auth'),
    path('login/', views.auth_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    path('cart/', views.cart, name='cart_direct'),
    path('home/cart/', views.cart, name='cart'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('home/wishlist/', views.wishlist, name='home_wishlist'),
    path('home/Wireless_Headphones/', views.Wireless_Headphones, name='Wireless_Headphones'),
    path('home/Classic-Sneakers/', views.Classic_Sneakers, name='Classic_Sneakers'),
    path('home/Leather-Backpack/', views.Leather_Backpack, name='Leather_Backpack'),
    path('home/Gaming-Mouse/', views.Gaming_Mouse, name='Gaming_Mouse'),
    path('home/Gaming-keyboard/', views.gaming_keyboard, name='gaming_keyboard'),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
