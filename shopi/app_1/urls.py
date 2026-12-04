from django.urls import path
from django.views.generic import TemplateView
from . import views
from . import api_views

urlpatterns = [
    # Page views
    path('', views.home, name='home'),
    path('home/', views.home, name='root_home'),
    path('account/', views.account, name='account'),
    path('dashboard/', views.account, name='dashboard'),
    path('cart/', views.cart, name='cart_direct'),
    path('home/cart/', views.cart, name='cart'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('home/wishlist/', views.wishlist, name='home_wishlist'),
    path('Log_In-or-Sign_Up/', views.auth_view, name='log_in_or_sign_up'),
    path('auth/', views.auth_view, name='auth'),
    path('login/', views.auth_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('home/Wireless_Headphones/', views.Wireless_Headphones, name='Wireless_Headphones'),
    path('home/Classic-Sneakers/', views.Classic_Sneakers, name='Classic_Sneakers'),
    path('home/Leather-Backpack/', views.Leather_Backpack, name='Leather_Backpack'),
    path('home/Gaming-Mouse/', views.Gaming_Mouse, name='Gaming_Mouse'),
    path('home/Gaming-keyboard/', views.gaming_keyboard, name='gaming_keyboard'),

    # REST API endpoints (Server-side Cart, Wishlist, Orders, Auth)
    path('api/cart/', api_views.cart_detail, name='api_cart_detail'),
    path('api/cart/items/', api_views.cart_add, name='api_cart_add'),
    path('api/cart/items/<str:item_id>/', api_views.cart_item_update, name='api_cart_item_update'),
    path('api/cart/items/<str:item_id>/delete/', api_views.cart_item_delete, name='api_cart_item_delete'),
    path('api/cart/clear/', api_views.cart_clear, name='api_cart_clear'),

    path('api/wishlist/', api_views.wishlist_detail, name='api_wishlist_detail'),
    path('api/wishlist/toggle/', api_views.wishlist_toggle, name='api_wishlist_toggle'),
    path('api/wishlist/items/<str:item_id>/', api_views.wishlist_item_delete, name='api_wishlist_item_delete'),

    path('api/orders/', api_views.orders_list, name='api_orders_list'),
    path('api/orders/<str:order_id>/', api_views.order_detail, name='api_order_detail'),
    path('api/orders/create/', api_views.checkout, name='api_orders_create'),
    path('api/checkout/', api_views.checkout, name='api_checkout'),
    path('api/auth/status/', api_views.auth_status, name='api_auth_status'),
    path('api/newsletter/subscribe/', views.subscribe_newsletter, name='newsletter_subscribe'),
    path('404/', TemplateView.as_view(template_name='404.html'), name='test_404'),
]
