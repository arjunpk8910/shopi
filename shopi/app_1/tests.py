import json
import uuid
from django.test import TestCase, Client
from django.conf import settings
from django.contrib.auth.hashers import make_password
from .models import ShopiUser, Product, Cart, CartItem, Wishlist, WishlistItem, Order, OrderItem, Subscriber
from .services import GUEST_COOKIE_NAME


class UserCartWishlistIsolationTests(TestCase):
    def setUp(self):
        # Retrieve or create test products (seeded in migration 0002)
        self.prod1, _ = Product.objects.get_or_create(
            slug='wireless-headphones',
            defaults={
                'name': 'Wireless Headphones',
                'price_minor': 8999,
                'currency': 'USD',
                'stock': 50,
                'is_active': True
            }
        )
        self.prod2, _ = Product.objects.get_or_create(
            slug='leather-backpack',
            defaults={
                'name': 'Leather Backpack',
                'price_minor': 7499,
                'currency': 'USD',
                'stock': 30,
                'is_active': True
            }
        )
        self.prod3, _ = Product.objects.get_or_create(
            slug='logitech-gaming-mouse',
            defaults={
                'name': 'Gaming Mouse',
                'price_minor': 11999,
                'currency': 'USD',
                'stock': 20,
                'is_active': True
            }
        )

        # Create User A
        self.user_a, _ = ShopiUser.objects.get_or_create(
            username='user_a_test',
            defaults={
                'email': 'user_a_test@example.com',
                'password_hash': make_password('password123')
            }
        )

        # Create User B
        self.user_b, _ = ShopiUser.objects.get_or_create(
            username='user_b_test',
            defaults={
                'email': 'user_b_test@example.com',
                'password_hash': make_password('password123')
            }
        )

    def login_client(self, client, user):
        """Simulate verified server session login and set session cookie"""
        session = client.session
        session['shopi_user_id'] = str(user.id)
        session['shopi_username'] = user.username
        session.save()
        client.cookies[settings.SESSION_COOKIE_NAME] = session.session_key

    def test_01_user_a_items_do_not_leak_to_user_b(self):
        """
        Test 1:
        Log in as A, add a cart item and a wishlist item. Log out.
        Log in as B: B sees an empty cart and wishlist.
        """
        client = Client()

        # 1. Log in as A
        self.login_client(client, self.user_a)

        # Add cart item for A
        resp = client.post(
            '/api/cart/items/',
            data=json.dumps({'product_id': str(self.prod1.id), 'quantity': 1}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()['count'], 1)

        # Add wishlist item for A
        resp = client.post(
            '/api/wishlist/toggle/',
            data=json.dumps({'product_id': str(self.prod1.id)}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['added'])
        self.assertEqual(resp.json()['count'], 1)

        # 2. Log out
        client.get('/logout/')

        # 3. Log in as B
        self.login_client(client, self.user_b)

        # Verify B sees an empty cart
        cart_resp = client.get('/api/cart/')
        self.assertEqual(cart_resp.status_code, 200)
        self.assertEqual(cart_resp.json()['count'], 0)
        self.assertEqual(len(cart_resp.json()['items']), 0)

        # Verify B sees an empty wishlist
        wish_resp = client.get('/api/wishlist/')
        self.assertEqual(wish_resp.status_code, 200)
        self.assertEqual(wish_resp.json()['count'], 0)
        self.assertEqual(len(wish_resp.json()['items']), 0)

    def test_02_user_b_adds_different_items_user_a_sees_only_own_items(self):
        """
        Test 2:
        Log in as B, add different items. Log out.
        Log in as A: A sees only A's items.
        """
        client = Client()

        # A has prod1 in cart and wishlist
        cart_a = Cart.objects.create(user=self.user_a)
        CartItem.objects.create(cart=cart_a, product=self.prod1, quantity=2)
        wish_a = Wishlist.objects.create(user=self.user_a)
        WishlistItem.objects.create(wishlist=wish_a, product=self.prod1)

        # Log in as B
        self.login_client(client, self.user_b)

        # B adds prod2 to cart
        resp = client.post(
            '/api/cart/items/',
            data=json.dumps({'product_id': str(self.prod2.id), 'quantity': 3}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()['count'], 3)

        # B adds prod3 to wishlist
        resp = client.post(
            '/api/wishlist/toggle/',
            data=json.dumps({'product_id': str(self.prod3.id)}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['count'], 1)

        # Log out B
        client.get('/logout/')

        # Log in as A
        self.login_client(client, self.user_a)

        # A sees only A's cart items (prod1 with qty 2)
        cart_resp = client.get('/api/cart/')
        self.assertEqual(cart_resp.status_code, 200)
        items = cart_resp.json()['items']
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['product_id'], str(self.prod1.id))
        self.assertEqual(items[0]['qty'], 2)

        # A sees only A's wishlist items (prod1)
        wish_resp = client.get('/api/wishlist/')
        self.assertEqual(wish_resp.status_code, 200)
        w_items = wish_resp.json()['items']
        self.assertEqual(len(w_items), 1)
        self.assertEqual(w_items[0]['product_id'], str(self.prod1.id))

    def test_03_as_b_calling_apis_using_a_item_ids_returns_404(self):
        """
        Test 3:
        As B, call the cart and wishlist APIs using A's item IDs: both return 404.
        """
        # Create A's cart item and wishlist item
        cart_a = Cart.objects.create(user=self.user_a)
        cart_item_a = CartItem.objects.create(cart=cart_a, product=self.prod1, quantity=1)

        wish_a = Wishlist.objects.create(user=self.user_a)
        wish_item_a = WishlistItem.objects.create(wishlist=wish_a, product=self.prod1)

        # Client logged in as User B
        client = Client()
        self.login_client(client, self.user_b)

        # B tries to update A's cart item -> 404
        resp = client.patch(
            f'/api/cart/items/{cart_item_a.id}/',
            data=json.dumps({'quantity': 5}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 404)

        # B tries to delete A's cart item -> 404
        resp = client.post(f'/api/cart/items/{cart_item_a.id}/delete/')
        self.assertEqual(resp.status_code, 404)

        # B tries to delete A's wishlist item -> 404
        resp = client.delete(f'/api/wishlist/items/{wish_item_a.id}/')
        self.assertEqual(resp.status_code, 404)

        # Verify A's data was NOT altered
        self.assertTrue(CartItem.objects.filter(id=cart_item_a.id).exists())
        self.assertTrue(WishlistItem.objects.filter(id=wish_item_a.id).exists())

    def test_04_logout_clears_session_and_sends_no_store_headers(self):
        """
        Test 4:
        Log out in one tab, then check: no old cart or wishlist data is accessible,
        and Cache-Control: no-store is sent on private views and API responses.
        """
        client = Client()
        self.login_client(client, self.user_a)

        # Verify no-store on private endpoints
        cart_resp = client.get('/api/cart/')
        self.assertIn('no-store', cart_resp['Cache-Control'])

        wish_resp = client.get('/api/wishlist/')
        self.assertIn('no-store', wish_resp['Cache-Control'])

        # Perform logout
        logout_resp = client.get('/logout/')
        self.assertEqual(logout_resp.status_code, 302)
        self.assertIn('no-store', logout_resp['Cache-Control'])

        # After logout, check other tab/request: session is cleared
        self.assertIsNone(client.session.get('shopi_user_id'))
        self.assertIsNone(client.session.get('shopi_username'))

        # Fetching wishlist unauthenticated returns count 0 and authenticated: false
        unauth_wish = client.get('/api/wishlist/')
        self.assertEqual(unauth_wish.json()['count'], 0)
        self.assertFalse(unauth_wish.json()['authenticated'])

    def test_05_guest_adds_items_then_logs_in_merges_and_deletes_guest_cart(self):
        """
        Test 5:
        Guest adds items, then logs in: items are merged into the user's cart
        and the guest cart is gone.
        """
        client = Client()

        # 1. Guest adds item
        resp = client.post(
            '/api/cart/items/',
            data=json.dumps({'product_id': str(self.prod1.id), 'quantity': 2}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        self.assertIn(GUEST_COOKIE_NAME, resp.cookies)
        guest_token = resp.cookies[GUEST_COOKIE_NAME].value

        # Verify guest cart in DB
        guest_cart = Cart.objects.filter(guest_token=uuid.UUID(guest_token)).first()
        self.assertIsNotNone(guest_cart)
        self.assertEqual(guest_cart.items.count(), 1)

        # 2. Guest logs in via /login/ (auth_view)
        login_resp = client.post('/login/', {
            'form_type': 'signin',
            'username': 'user_a_test',
            'password': 'password123'
        })
        self.assertEqual(login_resp.status_code, 302)

        # 3. Verify guest cart is deleted from DB
        self.assertFalse(Cart.objects.filter(guest_token=uuid.UUID(guest_token)).exists())

        # 4. Verify user A's cart now contains the merged items
        user_cart = Cart.objects.filter(user=self.user_a).first()
        self.assertIsNotNone(user_cart)
        merged_item = user_cart.items.filter(product=self.prod1).first()
        self.assertIsNotNone(merged_item)
        self.assertEqual(merged_item.quantity, 2)


class NewsletterSubscriberTests(TestCase):
    def test_newsletter_subscribe_valid_duplicate_and_invalid(self):
        client = Client()

        # 1. Valid subscription (with mixed case and whitespace -> normalized)
        resp = client.post(
            '/api/newsletter/subscribe/',
            data=json.dumps({'email': '  Agent@Network.ORG  '}),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.json()['ok'])
        self.assertTrue(Subscriber.objects.filter(email='agent@network.org', is_active=True).exists())

        # 2. Duplicate subscription returns 409
        dup_resp = client.post(
            '/api/newsletter/subscribe/',
            data=json.dumps({'email': 'agent@network.org'}),
            content_type='application/json'
        )
        self.assertEqual(dup_resp.status_code, 409)
        self.assertFalse(dup_resp.json()['ok'])
        self.assertTrue(dup_resp.json()['duplicate'])

        # 3. Invalid email returns 400
        bad_resp = client.post(
            '/api/newsletter/subscribe/',
            data=json.dumps({'email': 'not-an-email'}),
            content_type='application/json'
        )
        self.assertEqual(bad_resp.status_code, 400)
        self.assertFalse(bad_resp.json()['ok'])


class HeaderContextCountsIsolationTests(TestCase):
    def setUp(self):
        self.prod1, _ = Product.objects.get_or_create(
            slug='wireless-headphones',
            defaults={
                'name': 'Wireless Headphones',
                'price_minor': 8999,
                'currency': 'USD',
                'stock': 50,
                'is_active': True
            }
        )
        self.prod2, _ = Product.objects.get_or_create(
            slug='leather-backpack',
            defaults={
                'name': 'Leather Backpack',
                'price_minor': 7499,
                'currency': 'USD',
                'stock': 30,
                'is_active': True
            }
        )
        self.user_a = ShopiUser.objects.create(
            username='hdr_a',
            email='hdr_a@example.com',
            password_hash=make_password('pass123')
        )
        self.user_b = ShopiUser.objects.create(
            username='hdr_b',
            email='hdr_b@example.com',
            password_hash=make_password('pass123')
        )

    def test_header_counts_zero_when_unauthenticated_even_with_stale_cookies(self):
        client = Client()
        # Simulate stale legacy cookies left in browser
        client.cookies['shopi_cart'] = json.dumps([{'id': 'wireless-headphones', 'qty': 5}])
        client.cookies['shopi_wishlist'] = json.dumps([{'id': 'wireless-headphones'}])

        resp = client.get('/')
        self.assertEqual(resp.status_code, 200)
        self.assertIsNone(resp.context['current_user'])
        self.assertEqual(resp.context['cart_count'], 0)
        self.assertEqual(resp.context['wishlist_count'], 0)

    def test_header_counts_scoped_per_authenticated_user(self):
        cart_a = Cart.objects.create(user=self.user_a)
        CartItem.objects.create(cart=cart_a, product=self.prod1, quantity=3)
        wish_a = Wishlist.objects.create(user=self.user_a)
        WishlistItem.objects.create(wishlist=wish_a, product=self.prod1)
        WishlistItem.objects.create(wishlist=wish_a, product=self.prod2)

        cart_b = Cart.objects.create(user=self.user_b)
        CartItem.objects.create(cart=cart_b, product=self.prod2, quantity=1)

        client = Client()
        # Login as A
        client.post('/login/', {'form_type': 'signin', 'username': 'hdr_a', 'password': 'pass123'})
        resp_a = client.get('/')
        self.assertEqual(resp_a.context['current_user'], self.user_a)
        self.assertEqual(resp_a.context['cart_count'], 3)
        self.assertEqual(resp_a.context['wishlist_count'], 2)

        # Logout -> counts reset to 0
        client.get('/logout/')
        resp_anon = client.get('/')
        self.assertIsNone(resp_anon.context['current_user'])
        self.assertEqual(resp_anon.context['cart_count'], 0)
        self.assertEqual(resp_anon.context['wishlist_count'], 0)

        # Login as B -> sees only B's counts
        client.post('/login/', {'form_type': 'signin', 'username': 'hdr_b', 'password': 'pass123'})
        resp_b = client.get('/')
        self.assertEqual(resp_b.context['current_user'], self.user_b)
        self.assertEqual(resp_b.context['cart_count'], 1)
        self.assertEqual(resp_b.context['wishlist_count'], 0)
