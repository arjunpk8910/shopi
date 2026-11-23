import uuid
from django.db import models


class ShopiUser(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=50, unique=True)
    email = models.EmailField(max_length=255, unique=True)
    password_hash = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'shopi_users'

    def __str__(self):
        return self.username

    # Backward compatibility with existing view code referencing user.password
    @property
    def password(self):
        return self.password_hash

    @password.setter
    def password(self, val):
        self.password_hash = val


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    price_minor = models.IntegerField(help_text="Price in cents/minor units (e.g. 8999 for $89.99)")
    currency = models.CharField(max_length=10, default='USD')
    stock = models.IntegerField(default=100)
    is_active = models.BooleanField(default=True)
    image = models.CharField(max_length=500, blank=True, default='')
    category = models.CharField(max_length=100, blank=True, default='')
    url = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'products'

    def __str__(self):
        return self.name

    @property
    def price(self):
        return self.price_minor / 100.0


class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(ShopiUser, on_delete=models.CASCADE, null=True, blank=True, related_name='cart')
    guest_token = models.UUIDField(null=True, blank=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'carts'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | models.Q(guest_token__isnull=False),
                name='cart_user_or_guest_token_check'
            )
        ]

    def __str__(self):
        return f"Cart({self.user.username if self.user else self.guest_token})"

    @property
    def total_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal_minor(self):
        return sum(item.quantity * item.product.price_minor for item in self.items.select_related('product').all())

    @property
    def subtotal(self):
        return self.subtotal_minor / 100.0


class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    variant = models.CharField(max_length=100, default='Standard')
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cart_items'
        unique_together = ('cart', 'product')
        indexes = [
            models.Index(fields=['cart']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='cart_item_quantity_gt_zero'
            )
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"


class Wishlist(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(ShopiUser, on_delete=models.CASCADE, related_name='wishlist')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wishlists'

    def __str__(self):
        return f"Wishlist({self.user.username})"


class WishlistItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wishlist_items'
        unique_together = ('wishlist', 'product')
        indexes = [
            models.Index(fields=['wishlist']),
        ]

    def __str__(self):
        return f"{self.product.name} in {self.wishlist}"


class Order(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(ShopiUser, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=50, default='processing')
    total_minor = models.IntegerField()
    currency = models.CharField(max_length=10, default='USD')
    shipping_address = models.JSONField(default=dict, blank=True)
    placed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orders'
        indexes = [
            models.Index(fields=['user', '-placed_at']),
        ]

    def __str__(self):
        return f"Order {self.id} ({self.status})"

    @property
    def total(self):
        return self.total_minor / 100.0


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name_snapshot = models.CharField(max_length=255)
    unit_price_minor = models.IntegerField()
    quantity = models.IntegerField(default=1)

    class Meta:
        db_table = 'order_items'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='order_item_quantity_gt_zero'
            )
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product_name_snapshot}"

    # Backward compatibility with existing view code referencing user.password
    @property
    def password(self):
        return self.password_hash

    @password.setter
    def password(self, val):
        self.password_hash = val


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    price_minor = models.IntegerField(help_text="Price in cents/minor units (e.g. 8999 for $89.99)")
    currency = models.CharField(max_length=10, default='USD')
    stock = models.IntegerField(default=100)
    is_active = models.BooleanField(default=True)
    image = models.CharField(max_length=500, blank=True, default='')
    category = models.CharField(max_length=100, blank=True, default='')
    url = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'products'

    def __str__(self):
        return self.name

    @property
    def price(self):
        return self.price_minor / 100.0


class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(ShopiUser, on_delete=models.CASCADE, null=True, blank=True, related_name='cart')
    guest_token = models.UUIDField(null=True, blank=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'carts'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | models.Q(guest_token__isnull=False),
                name='cart_user_or_guest_token_check'
            )
        ]

    def __str__(self):
        return f"Cart({self.user.username if self.user else self.guest_token})"

    @property
    def total_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal_minor(self):
        return sum(item.quantity * item.product.price_minor for item in self.items.select_related('product').all())

    @property
    def subtotal(self):
        return self.subtotal_minor / 100.0


class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    variant = models.CharField(max_length=100, default='Standard')
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cart_items'
        unique_together = ('cart', 'product')
        indexes = [
            models.Index(fields=['cart']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='cart_item_quantity_gt_zero'
            )
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"


class Wishlist(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(ShopiUser, on_delete=models.CASCADE, related_name='wishlist')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wishlists'

    def __str__(self):
        return f"Wishlist({self.user.username})"


class WishlistItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wishlist_items'
        unique_together = ('wishlist', 'product')
        indexes = [
            models.Index(fields=['wishlist']),
        ]

    def __str__(self):
        return f"{self.product.name} in {self.wishlist}"


class Order(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(ShopiUser, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=50, default='processing')
    total_minor = models.IntegerField()
    currency = models.CharField(max_length=10, default='USD')
    shipping_address = models.JSONField(default=dict, blank=True)
    placed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orders'
        indexes = [
            models.Index(fields=['user', '-placed_at']),
        ]

    def __str__(self):
        return f"Order {self.id} ({self.status})"

    @property
    def total(self):
        return self.total_minor / 100.0


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name_snapshot = models.CharField(max_length=255)
    unit_price_minor = models.IntegerField()
    quantity = models.IntegerField(default=1)

    class Meta:
        db_table = 'order_items'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='order_item_quantity_gt_zero'
            )
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product_name_snapshot}"

