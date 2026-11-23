from django.db import migrations


def seed_products_and_migrate(apps, schema_editor):
    Product = apps.get_model('app_1', 'Product')
    ShopiUser = apps.get_model('app_1', 'ShopiUser')
    Cart = apps.get_model('app_1', 'Cart')
    Wishlist = apps.get_model('app_1', 'Wishlist')

    catalog = [
        {
            'slug': 'wireless-headphones',
            'name': 'Wireless Headphones',
            'price_minor': 8999,
            'currency': 'USD',
            'stock': 100,
            'is_active': True,
            'category': 'Electronics // Audio',
            'url': '/home/Wireless_Headphones/',
            'image': '/media/marshall_headphones_main.jpeg',
        },
        {
            'slug': 'leather-backpack',
            'name': 'Leather Backpack',
            'price_minor': 7499,
            'currency': 'USD',
            'stock': 85,
            'is_active': True,
            'category': 'Accessories // Gear',
            'url': '/home/Leather-Backpack/',
            'image': '/media/Leather_Backpack.jpeg',
        },
        {
            'slug': 'logitech-gaming-mouse',
            'name': 'Logitech MX Master 4',
            'price_minor': 11999,
            'currency': 'USD',
            'stock': 50,
            'is_active': True,
            'category': 'Precision // Workstation',
            'url': '/home/Gaming-Mouse/',
            'image': '/media/Logitech-MX-Master-4.jpeg',
        },
        {
            'slug': 'classic-sneakers',
            'name': 'Classic Sneakers',
            'price_minor': 5999,
            'currency': 'USD',
            'stock': 120,
            'is_active': True,
            'category': 'Apparel // Footwear',
            'url': '/home/Classic-Sneakers/',
            'image': '/media/Classic_Sneakers.jpeg',
        },
        {
            'slug': 'gaming-keyboard',
            'name': 'Gaming Keyboard',
            'price_minor': 4999,
            'currency': 'USD',
            'stock': 65,
            'is_active': True,
            'category': 'Peripherals // Tactile',
            'url': '/home/Gaming-keyboard/',
            'image': '/media/gaming-keyboard.jpeg',
        },
    ]

    for p in catalog:
        Product.objects.get_or_create(slug=p['slug'], defaults=p)

    # Ensure all existing users have empty server-side Cart and Wishlist if not already created
    for user in ShopiUser.objects.all():
        Cart.objects.get_or_create(user=user)
        Wishlist.objects.get_or_create(user=user)


def rollback(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('app_1', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_products_and_migrate, rollback),
    ]
