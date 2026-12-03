/**
 * SHOPI - Store & State Management
 * Server-backed Cart and Wishlist synchronization with user session isolation.
 * Prevents cross-user data leakage in the same browser.
 */

(function () {
  'use strict';

  // --- Utility CSRF & Cookie Helpers ---
  function getCookie(name) {
    const prefix = name + "=";
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      let c = cookies[i].trim();
      if (c.indexOf(prefix) === 0) {
        return decodeURIComponent(c.substring(prefix.length));
      }
    }
    return null;
  }

  function getCsrfToken() {
    return getCookie('csrftoken') || '';
  }

  // --- API Fetch Wrapper with Cache Prevention ---
  async function apiFetch(url, options = {}) {
    const headers = {
      'Accept': 'application/json',
      'Cache-Control': 'no-cache, no-store',
      ...(options.headers || {})
    };

    if (options.method && options.method.toUpperCase() !== 'GET') {
      const csrf = getCsrfToken();
      if (csrf) headers['X-CSRFToken'] = csrf;
      if (!headers['Content-Type']) headers['Content-Type'] = 'application/json';
    }

    try {
      const resp = await fetch(url, {
        ...options,
        headers,
        credentials: 'same-origin',
        cache: 'no-store'
      });
      return resp;
    } catch (err) {
      console.warn('[ShopiStore] Network error contacting API:', err);
      return null;
    }
  }

  // In-memory runtime state (scoped to active tab and server response)
  let activeUserId = null;
  let cartData = {
    items: [],
    count: 0,
    unique_count: 0,
    subtotal: 0.00,
    shipping: 0.00,
    total: 0.00,
    free_shipping_eligible: false
  };

  let wishlistData = {
    items: [],
    count: 0
  };

  function purgeLegacyClientStorage() {
    try {
      const keysToRemove = [
        'shopi_cart_v2',
        'shopi_wishlist_v2',
        'shopi_cart',
        'shopi_wishlist'
      ];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && (k.startsWith('shopi_cart_') || k.startsWith('shopi_wishlist_') || k.startsWith('shopi_user_'))) {
          keysToRemove.push(k);
        }
      }
      keysToRemove.forEach(k => {
        try { localStorage.removeItem(k); } catch (e) {}
      });

      document.cookie = "shopi_cart=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;";
      document.cookie = "shopi_wishlist=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;";
    } catch (e) {}
  }

  function clearAllClientState() {
    purgeLegacyClientStorage();

    cartData = {
      items: [],
      count: 0,
      unique_count: 0,
      subtotal: 0.00,
      shipping: 0.00,
      total: 0.00,
      free_shipping_eligible: false
    };

    wishlistData = {
      items: [],
      count: 0
    };

    ShopiStore.updateBadges();
    window.dispatchEvent(new CustomEvent('shopi:cart-updated', { detail: { items: [] } }));
    window.dispatchEvent(new CustomEvent('shopi:wishlist-updated', { detail: { items: [] } }));
  }

  // Always purge legacy global localStorage/cookies on script load
  purgeLegacyClientStorage();

  // Check if logout signal cookie is present
  if (getCookie('shopi_logged_out')) {
    clearAllClientState();
    try {
      localStorage.setItem('shopi_logout_broadcast', Date.now().toString());
    } catch (e) {}
    document.cookie = "shopi_logged_out=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;";
  }

  // --- Cart Object ---
  const ShopiCart = {
    get() {
      return cartData.items || [];
    },

    getSummary() {
      return {
        count: cartData.count || 0,
        uniqueCount: cartData.unique_count || (cartData.items ? cartData.items.length : 0),
        subtotal: parseFloat(cartData.subtotal || 0),
        shipping: parseFloat(cartData.shipping || 0),
        total: parseFloat(cartData.total || 0),
        freeShippingEligible: Boolean(cartData.free_shipping_eligible)
      };
    },

    count() {
      return cartData.count || 0;
    },

    uniqueCount() {
      return cartData.items ? cartData.items.length : 0;
    },

    async add(item, qty = 1) {
      qty = parseInt(qty, 10) || 1;
      const payload = {
        product_id: item.id || item.slug || item.name,
        quantity: qty,
        variant: item.color || item.variant || 'Standard'
      };

      const resp = await apiFetch('/api/cart/items/', {
        method: 'POST',
        body: JSON.stringify(payload)
      });

      if (resp && resp.ok) {
        const data = await resp.json();
        ShopiCart._applyServerData(data);
        return cartData.items;
      }
      return cartData.items;
    },

    async updateQty(id, qty) {
      qty = parseInt(qty, 10);
      const url = `/api/cart/items/${encodeURIComponent(id)}/`;
      const resp = await apiFetch(url, {
        method: 'PATCH',
        body: JSON.stringify({ qty: qty })
      });

      if (resp && resp.ok) {
        const data = await resp.json();
        ShopiCart._applyServerData(data);
        return cartData.items;
      }
      return cartData.items;
    },

    async remove(id) {
      const url = `/api/cart/items/${encodeURIComponent(id)}/delete/`;
      const resp = await apiFetch(url, {
        method: 'POST'
      });

      if (resp && resp.ok) {
        const data = await resp.json();
        ShopiCart._applyServerData(data);
        return cartData.items;
      }
      return cartData.items;
    },

    async clear() {
      const resp = await apiFetch('/api/cart/clear/', {
        method: 'POST'
      });

      if (resp && resp.ok) {
        const data = await resp.json();
        ShopiCart._applyServerData(data);
        return cartData.items;
      }
      return cartData.items;
    },

    _applyServerData(data) {
      cartData = {
        items: data.items || [],
        count: data.count || 0,
        unique_count: data.unique_count || (data.items ? data.items.length : 0),
        subtotal: parseFloat(data.subtotal || 0),
        shipping: parseFloat(data.shipping || 0),
        total: parseFloat(data.total || 0),
        free_shipping_eligible: Boolean(data.free_shipping_eligible)
      };

      ShopiStore.updateBadges();
      window.dispatchEvent(new CustomEvent('shopi:cart-updated', { detail: { items: cartData.items } }));
    }
  };

  // --- Wishlist Object ---
  const ShopiWishlist = {
    get() {
      return wishlistData.items || [];
    },

    count() {
      return wishlistData.items ? wishlistData.items.length : 0;
    },

    has(id) {
      if (!id) return false;
      const ref = String(id).toLowerCase();
      return (wishlistData.items || []).some(i =>
        String(i.id).toLowerCase() === ref ||
        String(i.product_id).toLowerCase() === ref ||
        String(i.slug || '').toLowerCase() === ref ||
        String(i.name || '').toLowerCase() === ref
      );
    },

    async toggle(item) {
      const payload = {
        product_id: item.id || item.slug || item.name
      };

      const resp = await apiFetch('/api/wishlist/toggle/', {
        method: 'POST',
        body: JSON.stringify(payload)
      });

      if (resp) {
        if (resp.status === 401) {
          ShopiStore.showToast('Please sign in to save items to your wishlist.', {
            type: 'info',
            actionText: 'Sign In',
            actionUrl: '/login/'
          });
          return { added: false, items: wishlistData.items, authenticated: false };
        }
        if (resp.ok) {
          const data = await resp.json();
          ShopiWishlist._applyServerData(data);
          return { added: data.added, items: wishlistData.items, authenticated: true };
        }
      }
      return { added: false, items: wishlistData.items };
    },

    async remove(id) {
      const url = `/api/wishlist/items/${encodeURIComponent(id)}/`;
      const resp = await apiFetch(url, {
        method: 'DELETE'
      });

      if (resp && resp.ok) {
        const data = await resp.json();
        ShopiWishlist._applyServerData(data);
        return wishlistData.items;
      }
      return wishlistData.items;
    },

    async moveToCart(id, qty = 1) {
      const item = (wishlistData.items || []).find(i =>
        String(i.id) === String(id) || String(i.product_id) === String(id) || String(i.slug) === String(id)
      );
      if (item) {
        await ShopiCart.add(item, qty);
        await ShopiWishlist.remove(id);
        return true;
      }
      return false;
    },

    _applyServerData(data) {
      wishlistData = {
        items: data.items || [],
        count: data.count || (data.items ? data.items.length : 0)
      };

      ShopiStore.updateBadges();
      window.dispatchEvent(new CustomEvent('shopi:wishlist-updated', { detail: { items: wishlistData.items } }));
    }
  };

  // --- Core Store Controller ---
  const ShopiStore = {
    async syncWithServer() {
      const authResp = await apiFetch('/api/auth/status/');
      let currentAuth = null;
      if (authResp && authResp.ok) {
        currentAuth = await authResp.json();
      }

      const prevUser = activeUserId;
      activeUserId = currentAuth && currentAuth.authenticated ? currentAuth.user_id : null;

      if (prevUser !== null && prevUser !== activeUserId) {
        clearAllClientState();
      }

      if (!activeUserId) {
        // Unauthenticated: reset wishlist to 0; cart comes strictly from server guest session if any
        ShopiWishlist._applyServerData({ items: [], count: 0 });
        const cartResp = await apiFetch('/api/cart/');
        if (cartResp && cartResp.ok) {
          const cData = await cartResp.json();
          ShopiCart._applyServerData(cData);
        } else {
          ShopiCart._applyServerData({ items: [], count: 0 });
        }
        return;
      }

      const [cartResp, wishResp] = await Promise.all([
        apiFetch('/api/cart/'),
        apiFetch('/api/wishlist/')
      ]);

      if (cartResp && cartResp.ok) {
        const cData = await cartResp.json();
        ShopiCart._applyServerData(cData);
      }

      if (wishResp && wishResp.ok) {
        const wData = await wishResp.json();
        ShopiWishlist._applyServerData(wData);
      }
    },

    updateBadges() {
      const cartCount = ShopiCart.count();
      const wishlistCount = ShopiWishlist.count();

      const cartBadges = document.querySelectorAll('#cart-badge, .header-badge-count, .mobile-cart-count, .account-cart-count');
      cartBadges.forEach(badge => {
        badge.textContent = cartCount;
        if (badge.id === 'cart-badge' || badge.classList.contains('header-badge-count')) {
          badge.style.display = cartCount > 0 ? 'inline-flex' : 'none';
        }
      });

      const wishlistBadges = document.querySelectorAll('#saved-items, .saved-items-count, .mobile-wishlist-count, .account-wishlist-count');
      wishlistBadges.forEach(badge => {
        badge.textContent = wishlistCount;
        if (badge.id === 'saved-items' || badge.classList.contains('saved-items-count')) {
          badge.style.display = wishlistCount > 0 ? 'inline-flex' : 'none';
        }
      });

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

    showToast(message, options = {}) {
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
        ? `<svg width="18" height="18" fill="#ef4444" stroke="#ef4444" viewBox="0 0 24 24"><path d="M21 8.25c0-2.485-2.099-4.5-4.688-4.5-1.935 0-3.597 1.126-4.312 2.733-.715-1.607-2.377-2.733-4.313-2.733C5.1 3.75 3 5.765 3 8.25c0 7.22 9 12 9 12s9-4.78 9-12z"/></svg>`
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
      document.addEventListener('click', async (e) => {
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

          await ShopiCart.add(item, qty);
          ShopiStore.showToast(`<strong>${item.name}</strong> added to bag!`, {
            actionText: 'View Bag',
            actionUrl: '/home/cart/'
          });

          const originalText = addBtn.innerHTML;
          addBtn.setAttribute('data-original-html', originalText);
          addBtn.classList.add('btn-success-feedback');
          setTimeout(() => {
            addBtn.classList.remove('btn-success-feedback');
          }, 1500);
        }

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
          await ShopiCart.add(item, qty);
          window.location.href = '/home/cart/';
        }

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
          const res = await ShopiWishlist.toggle(item);
          if (res.authenticated === false) {
            return;
          }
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

  window.ShopiCart = ShopiCart;
  window.ShopiWishlist = ShopiWishlist;
  window.ShopiStore = ShopiStore;

  document.addEventListener('DOMContentLoaded', () => {
    ShopiStore.bindEvents();
    ShopiStore.syncWithServer();
  });

  window.addEventListener('pageshow', () => {
    ShopiStore.syncWithServer();
  });

  window.addEventListener('storage', (e) => {
    if (e.key === 'shopi_logout_broadcast') {
      clearAllClientState();
    }
  });

})();
