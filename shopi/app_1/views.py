import json

from django.shortcuts import render

# Create your views here.
def home(request):
    return render(request, 'home.html')


def account(request):
    return render(request, 'account.html')

def cart(request):
   return render(request, 'cart.html') 

def log_in_or_sign_up(request):
   return render(request, 'log_in_or_sign_up.html')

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
