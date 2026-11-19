/**
 * SHOPI - Store & State Management
 * Handles Cart and Wishlist persistence (localStorage + cookies),
 * dynamic UI updates, badge counts, and notifications.
 */

(function () {
  'use strict';

  // --- Cookie Helpers ---
  function getCookie(name) {
    const prefix = name + "=";
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      let c = cookies[i].trim();
      if (c.indexOf(prefix) === 0) {
        try {
          return JSON.parse(decodeURIComponent(c.substring(prefix.length)));
        } catch (e) {
          return null;
        }
      }
    }
    return null;
  }

  function setCookie(name, value, days) {
    const d = new Date();
    d.setTime(d.getTime() + (days || 30) * 24 * 60 * 60 * 1000);
    const expires = "expires=" + d.toUTCString();
    document.cookie = name + "=" + encodeURIComponent(JSON.stringify(value)) + "; " + expires + "; path=/; SameSite=Lax";
  }

  // --- Storage Keys ---
  const CART_KEY = 'shopi_cart_v2';
  const WISHLIST_KEY = 'shopi_wishlist_v2';

  // --- Cart Object ---
  const ShopiCart = {
    get() {
      try {
        const stored = localStorage.getItem(CART_KEY);
        if (stored) return JSON.parse(stored);
      } catch (e) {}
      const fromCookie = getCookie('shopi_cart');
      if (Array.isArray(fromCookie)) return fromCookie;
      return [];
    },

    save(items) {
      try {
        localStorage.setItem(CART_KEY, JSON.stringify(items));
      } catch (e) {}
      setCookie('shopi_cart', items, 30);
      ShopiStore.updateBadges();
      window.dispatchEvent(new CustomEvent('shopi:cart-updated', { detail: { items } }));
    },

    add(item, qty) {
      qty = parseInt(qty, 10) || 1;
      const items = this.get();
      const existing = items.find(i => (i.id && i.id === item.id) || (i.name && i.name === item.name));
      if (existing) {
        existing.qty = (parseInt(existing.qty, 10) || 1) + qty;
      } else {
        items.push({
          id: item.id || 'item-' + Date.now(),
          name: item.name || 'Unnamed Product',
          price: parseFloat(item.price) || 0,
          image: item.image || '/static/shopping-bag.svg',
          color: item.color || 'Standard',
          url: item.url || '/home/',
          qty: qty
        });
      }
      this.save(items);
      return items;
    },

    updateQty(id, qty) {
      qty = parseInt(qty, 10);
      let items = this.get();
      if (qty <= 0) {
        items = items.filter(i => i.id !== id && i.name !== id);
      } else {
        const target = items.find(i => i.id === id || i.name === id);
        if (target) target.qty = qty;
      }
      this.save(items);
      return items;
    },

    remove(id) {
      let items = this.get();
      items = items.filter(i => i.id !== id && i.name !== id);
      this.save(items);
      return items;
    },

    clear() {
      this.save([]);
      return [];
    },

    count() {
      return this.get().reduce((sum, item) => sum + (parseInt(item.qty, 10) || 1), 0);
    },

    uniqueCount() {
      return this.get().length;
    },

    getSummary() {
      const items = this.get();
      const count = items.reduce((sum, i) => sum + (parseInt(i.qty, 10) || 1), 0);
      const subtotal = items.reduce((sum, i) => sum + (parseFloat(i.price) || 0) * (parseInt(i.qty, 10) || 1), 0);
      const shipping = count > 0 && subtotal < 100 ? 12.00 : 0.00;
      const total = subtotal + shipping;
      return {
        count,
        uniqueCount: items.length,
        subtotal: parseFloat(subtotal.toFixed(2)),
        shipping: parseFloat(shipping.toFixed(2)),
        total: parseFloat(total.toFixed(2)),
        freeShippingEligible: subtotal >= 100
      };
    }
  };

  // --- Wishlist Object ---
  const ShopiWishlist = {
    get() {
      try {
        const stored = localStorage.getItem(WISHLIST_KEY);
        if (stored) return JSON.parse(stored);
      } catch (e) {}
      const fromCookie = getCookie('shopi_wishlist');
      if (Array.isArray(fromCookie)) return fromCookie;
      return [];
    },

    save(items) {
      try {
        localStorage.setItem(WISHLIST_KEY, JSON.stringify(items));
      } catch (e) {}
      setCookie('shopi_wishlist', items, 30);
      ShopiStore.updateBadges();
      window.dispatchEvent(new CustomEvent('shopi:wishlist-updated', { detail: { items } }));
    },

    has(id) {
      return this.get().some(i => i.id === id || i.name === id);
    },

    add(item) {
      const items = this.get();
      if (!this.has(item.id || item.name)) {
        items.push({
          id: item.id || 'item-' + Date.now(),
          name: item.name || 'Unnamed Product',
          price: parseFloat(item.price) || 0,
          image: item.image || '/static/shopping-bag.svg',
          category: item.category || 'Gear',
          url: item.url || '/home/'
        });
        this.save(items);
      }
      return items;
    },

    remove(id) {
      let items = this.get();
      items = items.filter(i => i.id !== id && i.name !== id);
      this.save(items);
      return items;
    },

    toggle(item) {
      const id = item.id || item.name;
      if (this.has(id)) {
        this.remove(id);
        return { added: false, items: this.get() };
      } else {
        this.add(item);
        return { added: true, items: this.get() };
      }
    },

    count() {
      return this.get().length;
    },

    moveToCart(id, qty) {
      const item = this.get().find(i => i.id === id || i.name === id);
      if (item) {
        ShopiCart.add(item, qty || 1);
        this.remove(id);
        return true;
      }
      return false;
    }
  };

  // --- Core Store Controller ---
  const ShopiStore = {
    updateBadges() {
      const cartCount = ShopiCart.count();
      const wishlistCount = ShopiWishlist.count();

      // Cart badges
      const cartBadges = document.querySelectorAll('#cart-badge, .header-badge-count, .mobile-cart-count, .account-cart-count');
      cartBadges.forEach(badge => {
        badge.textContent = cartCount;
        if (badge.id === 'cart-badge' || badge.classList.contains('header-badge-count')) {
          badge.style.display = cartCount > 0 ? 'inline-flex' : 'none';
        }
      });

      // Wishlist badges
      const wishlistBadges = document.querySelectorAll('#saved-items, .saved-items-count, .mobile-wishlist-count, .account-wishlist-count');
      wishlistBadges.forEach(badge => {
        badge.textContent = wishlistCount;
        if (badge.id === 'saved-items' || badge.classList.contains('saved-items-count')) {
          badge.style.display = wishlistCount > 0 ? 'inline-flex' : 'none';
        }
      });

      // Update wishlist toggle buttons active state
      document.querySelectorAll('[data-action="toggle-wishlist"], .wishlist-toggle-btn').forEach(btn => {
        const id = btn.dataset.id || btn.dataset.name;
        if (!id) return;
        const isSaved = ShopiWishlist.has(id);
        if (isSaved) {
          btn.classList.add('saved', 'active');
          const txt = btn.querySelector('.wishlist-btn-text');
          if (txt) txt.textContent = 'Saved in Wishlist';
        } else {
          btn.classList.remove('saved', 'active');
          const txt = btn.querySelector('.wishlist-btn-text');
          if (txt) txt.textContent = 'Add to Wishlist';
        }
      });
    },

    showToast(message, options) {
      options = options || {};
      let container = document.getElementById('shopi-toast-shelf');
      if (!container) {
        container = document.createElement('div');
        container.id = 'shopi-toast-shelf';
        container.className = 'shopi-toast-shelf';
        document.body.appendChild(container);
      }

      const toast = document.createElement('div');
      toast.className = 'shopi-toast-item ' + (options.type || 'info');

      let actionHtml = '';
      if (options.actionText && options.actionUrl) {
        actionHtml = `<a href="${options.actionUrl}" class="shopi-toast-action">${options.actionText} &rarr;</a>`;
      }

      const icon = options.type === 'wishlist' 
        ? `<svg width="18" height="18" fill="#f43f5e" viewBox="0 0 24 24"><path d="M21 8.25c0-2.485-2.099-4.5-4.688-4.5-1.935 0-3.597 1.126-4.312 2.733-.715-1.607-2.377-2.733-4.313-2.733C5.1 3.75 3 5.765 3 8.25c0 7.22 9 12 9 12s9-4.78 9-12z"/></svg>`
        : `<svg width="18" height="18" fill="none" stroke="#e5a93c" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5"/></svg>`;

      toast.innerHTML = `
        <div class="shopi-toast-icon">${icon}</div>
        <div class="shopi-toast-body">
          <div class="shopi-toast-msg">${message}</div>
          ${actionHtml}
        </div>
        <button type="button" class="shopi-toast-close" aria-label="Close notification">&times;</button>
      `;

      toast.querySelector('.shopi-toast-close').addEventListener('click', () => {
        toast.classList.add('hide');
        setTimeout(() => toast.remove(), 250);
      });

      container.appendChild(toast);
      requestAnimationFrame(() => toast.classList.add('show'));

      setTimeout(() => {
        if (toast.parentElement) {
          toast.classList.remove('show');
          toast.classList.add('hide');
          setTimeout(() => toast.remove(), 250);
        }
      }, options.duration || 3500);
    },

    bindEvents() {
      // Global click handler for data-actions
      document.addEventListener('click', (e) => {
        // Quantity picker buttons (+ and -)
        const decBtn = e.target.closest('#prod-dec, .prod-dec-btn');
        if (decBtn) {
          e.preventDefault();
          const inp = document.getElementById('product-qty');
          if (inp) inp.value = Math.max(1, (parseInt(inp.value, 10) || 1) - 1);
          return;
        }

        const incBtn = e.target.closest('#prod-inc, .prod-inc-btn');
        if (incBtn) {
          e.preventDefault();
          const inp = document.getElementById('product-qty');
          if (inp) inp.value = Math.min(99, (parseInt(inp.value, 10) || 1) + 1);
          return;
        }

        // Add to Cart
        const addBtn = e.target.closest('[data-action="add-to-cart"]');
        if (addBtn) {
          e.preventDefault();
          const item = {
            id: addBtn.dataset.id,
            name: addBtn.dataset.name,
            price: addBtn.dataset.price,
            image: addBtn.dataset.image,
            color: addBtn.dataset.color || 'Default',
            url: addBtn.dataset.url || window.location.pathname
          };
          const qtyInput = document.getElementById('product-qty');
          const qty = qtyInput ? parseInt(qtyInput.value, 10) || 1 : 1;
          ShopiCart.add(item, qty);
          ShopiStore.showToast(`<strong>${item.name}</strong> added to bag!`, {
            actionText: 'View Bag',
            actionUrl: '/home/cart/'
          });

          // Visual feedback on button
          const originalText = addBtn.innerHTML;
          addBtn.setAttribute('data-original-html', originalText);
          addBtn.classList.add('btn-success-feedback');
          setTimeout(() => {
            addBtn.classList.remove('btn-success-feedback');
          }, 1500);
        }

        // Buy Now
        const buyBtn = e.target.closest('[data-action="buy-now"]');
        if (buyBtn) {
          e.preventDefault();
          const item = {
            id: buyBtn.dataset.id,
            name: buyBtn.dataset.name,
            price: buyBtn.dataset.price,
            image: buyBtn.dataset.image,
            color: buyBtn.dataset.color || 'Default',
            url: buyBtn.dataset.url || window.location.pathname
          };
          const qtyInput = document.getElementById('product-qty');
          const qty = qtyInput ? parseInt(qtyInput.value, 10) || 1 : 1;
          ShopiCart.add(item, qty);
          window.location.href = '/home/cart/';
        }

        // Toggle Wishlist
        const wishBtn = e.target.closest('[data-action="toggle-wishlist"], .wishlist-toggle-btn');
        if (wishBtn) {
          e.preventDefault();
          const item = {
            id: wishBtn.dataset.id,
            name: wishBtn.dataset.name,
            price: wishBtn.dataset.price,
            image: wishBtn.dataset.image,
            category: wishBtn.dataset.category || 'Gear',
            url: wishBtn.dataset.url || window.location.pathname
          };
          const res = ShopiWishlist.toggle(item);
          if (res.added) {
            ShopiStore.showToast(`Saved <strong>${item.name}</strong> to wishlist!`, {
              type: 'wishlist',
              actionText: 'View Wishlist',
              actionUrl: '/wishlist/'
            });
          } else {
            ShopiStore.showToast(`Removed <strong>${item.name}</strong> from wishlist.`, {
              type: 'info'
            });
          }
        }
      });
    }
  };

  // Expose to window
  window.ShopiCart = ShopiCart;
  window.ShopiWishlist = ShopiWishlist;
  window.ShopiStore = ShopiStore;

  // Initialize
  document.addEventListener('DOMContentLoaded', () => {
    ShopiStore.updateBadges();
    ShopiStore.bindEvents();
  });

  // Re-sync across tabs
  window.addEventListener('storage', (e) => {
    if (e.key === CART_KEY || e.key === WISHLIST_KEY) {
      ShopiStore.updateBadges();
      window.dispatchEvent(new CustomEvent('shopi:cart-updated', { detail: { items: ShopiCart.get() } }));
      window.dispatchEvent(new CustomEvent('shopi:wishlist-updated', { detail: { items: ShopiWishlist.get() } }));
    }
  });

})();
