from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('account/', views.account, name='account'),
    path('Log_In-or-Sign_Up/', views.auth_view, name='log_in_or_sign_up'),
    path('auth/', views.auth_view, name='auth'),
    path('login/', views.auth_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
