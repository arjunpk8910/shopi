/**
 * SHOPI - Cart Page Script
 * Powers dynamic rendering, responsive item layout, quantity adjustments,
 * and seamless synchronization with ShopiStore.
 */

document.addEventListener('DOMContentLoaded', function () {
  const container = document.getElementById('cart-items-container');
  const countPill = document.getElementById('cart-total-count');
  const clearBtn = document.getElementById('btn-clear-cart');
  const subtotalEl = document.getElementById('summary-subtotal');
  const shippingEl = document.getElementById('summary-shipping');
  const totalEl = document.getElementById('summary-total');
  const shippingText = document.getElementById('shipping-progress-text');
  const shippingFill = document.getElementById('shipping-progress-fill');
  const checkoutBtn = document.getElementById('btn-checkout');

  function renderCart() {
    if (!window.ShopiCart) return;

    const items = ShopiCart.get();
    const summary = ShopiCart.getSummary();

    // Update count pill
    if (countPill) {
      countPill.textContent = `${summary.count} item${summary.count === 1 ? '' : 's'}`;
    }

    // Toggle Clear Cart button
    if (clearBtn) {
      clearBtn.style.display = items.length > 0 ? 'inline-block' : 'none';
    }

    // Update Summary Box
    if (subtotalEl) subtotalEl.textContent = `$${summary.subtotal.toFixed(2)}`;
    if (shippingEl) {
      shippingEl.textContent = summary.count === 0 ? '$0.00' : (summary.freeShippingEligible ? 'FREE' : `$${summary.shipping.toFixed(2)}`);
      shippingEl.style.color = summary.freeShippingEligible && summary.count > 0 ? 'var(--accent, #e5a93c)' : '';
    }
    if (totalEl) totalEl.textContent = `$${summary.total.toFixed(2)}`;

    // Shipping progress calculation
    if (shippingText && shippingFill) {
      if (summary.count === 0) {
        shippingText.textContent = 'Add $100.00 for Free Express Delivery';
        shippingFill.style.width = '0%';
      } else if (summary.freeShippingEligible) {
        shippingText.textContent = '✓ You unlocked Free Express Delivery!';
        shippingFill.style.width = '100%';
        shippingFill.style.backgroundColor = 'var(--accent, #e5a93c)';
      } else {
        const remaining = (100 - summary.subtotal).toFixed(2);
        const percent = Math.min(100, Math.max(5, (summary.subtotal / 100) * 100));
        shippingText.textContent = `Add $${remaining} more for Free Express Delivery`;
        shippingFill.style.width = `${percent}%`;
        shippingFill.style.backgroundColor = '';
      }
    }

    // Disable checkout button when cart is empty
    if (checkoutBtn) {
      if (items.length === 0) {
        checkoutBtn.setAttribute('disabled', 'true');
        checkoutBtn.style.opacity = '0.5';
        checkoutBtn.style.cursor = 'not-allowed';
      } else {
        checkoutBtn.removeAttribute('disabled');
        checkoutBtn.style.opacity = '1';
        checkoutBtn.style.cursor = 'pointer';
      }
    }

    // Render Items
    if (!container) return;

    if (items.length === 0) {
      container.innerHTML = `
        <div class="cart-empty-card">
          <div class="empty-icon-box">
            <svg width="44" height="44" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round"
                d="M15.75 10.5V6a3.75 3.75 0 10-7.5 0v4.5m11.356-1.993l1.263 12c.07.665-.45 1.243-1.119 1.243H4.25a1.125 1.125 0 01-1.12-1.243l1.264-12A1.125 1.125 0 015.513 7.5h12.974c.576 0 1.059.435 1.119 1.007zM8.625 10.5a.375.375 0 11-.75 0 .375.375 0 01.75 0zm7.5 0a.375.375 0 11-.75 0 .375.375 0 01.75 0z" />
            </svg>
          </div>
          <h3>Your shopping bag is empty</h3>
          <p>Discover high-precision audio hardware, mechanical keyboards, and crafted gear designed for responsive control.</p>
          <a href="/home/" class="btn-primary empty-shop-btn">
            <span>Explore Collection</span>
            <svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3" />
            </svg>
          </a>
        </div>
      `;
      return;
    }

    // Render items list
    let html = '';
    items.forEach(item => {
      const lineTotal = ((parseFloat(item.price) || 0) * (parseInt(item.qty, 10) || 1)).toFixed(2);
      html += `
        <article class="cart-item" data-id="${item.id}" data-name="${item.name}">
          <a href="${item.url || '/home/'}" class="cart-item-img-link" aria-label="View ${item.name}">
            <img src="${item.image || '/static/shopping-bag.svg'}" alt="${item.name}" class="cart-item-img" onerror="this.src='/static/shopping-bag.svg'">
          </a>

          <div class="item-info">
            <div class="item-title-row">
              <a href="${item.url || '/home/'}" class="item-title-link">
                <h3>${item.name}</h3>
              </a>
              <span class="item-unit-price">$${parseFloat(item.price).toFixed(2)} each</span>
            </div>

            <div class="item-meta">Config: <span class="meta-tag">${item.color || 'Standard'}</span></div>

            <div class="item-controls-row">
              <div class="quantity-box" aria-label="Quantity selector">
                <button type="button" class="qty-btn dec-btn" data-id="${item.id}" aria-label="Decrease quantity">−</button>
                <span class="qty-val">${item.qty}</span>
                <button type="button" class="qty-btn inc-btn" data-id="${item.id}" aria-label="Increase quantity">+</button>
              </div>

              <div class="item-actions">
                <button type="button" class="item-action-link move-wishlist-btn" data-id="${item.id}">
                  <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M21 8.25c0-2.485-2.099-4.5-4.688-4.5-1.935 0-3.597 1.126-4.312 2.733-.715-1.607-2.377-2.733-4.313-2.733C5.1 3.75 3 5.765 3 8.25c0 7.22 9 12 9 12s9-4.78 9-12z" />
                  </svg>
                  <span>Save for Later</span>
                </button>
                <button type="button" class="item-action-link remove-btn danger" data-id="${item.id}">
                  <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
                  </svg>
                  <span>Remove</span>
                </button>
              </div>
            </div>
          </div>

          <div class="item-total-col">
            <span class="item-total-price">$${lineTotal}</span>
          </div>
        </article>
      `;
    });

    container.innerHTML = html;
  }

  // Bind Actions on Cart Container
  if (container) {
    container.addEventListener('click', function (e) {
      // Decrease quantity
      const dec = e.target.closest('.dec-btn');
      if (dec) {
        const id = dec.dataset.id;
        const item = ShopiCart.get().find(i => i.id === id);
        if (item) {
          ShopiCart.updateQty(id, (item.qty || 1) - 1);
        }
        return;
      }

      // Increase quantity
      const inc = e.target.closest('.inc-btn');
      if (inc) {
        const id = inc.dataset.id;
        const item = ShopiCart.get().find(i => i.id === id);
        if (item) {
          ShopiCart.updateQty(id, (item.qty || 1) + 1);
        }
        return;
      }

      // Remove item
      const rem = e.target.closest('.remove-btn');
      if (rem) {
        const id = rem.dataset.id;
        const item = ShopiCart.get().find(i => i.id === id);
        ShopiCart.remove(id);
        if (window.ShopiStore) {
          ShopiStore.showToast(`Removed <strong>${item ? item.name : 'Item'}</strong> from bag.`);
        }
        return;
      }

      // Move to Wishlist
      const wish = e.target.closest('.move-wishlist-btn');
      if (wish) {
        const id = wish.dataset.id;
        const item = ShopiCart.get().find(i => i.id === id);
        if (item && window.ShopiWishlist) {
          ShopiWishlist.add(item);
          ShopiCart.remove(id);
          if (window.ShopiStore) {
            ShopiStore.showToast(`Moved <strong>${item.name}</strong> to your Wishlist!`, {
              type: 'wishlist',
              actionText: 'View Wishlist',
              actionUrl: '/wishlist/'
            });
          }
        }
        return;
      }
    });
  }

  // Clear Bag Action
  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      if (confirm('Are you sure you want to remove all items from your bag?')) {
        ShopiCart.clear();
        if (window.ShopiStore) {
          ShopiStore.showToast('Your shopping bag has been cleared.');
        }
      }
    });
  }

  // Checkout simulation
  if (checkoutBtn) {
    checkoutBtn.addEventListener('click', function () {
      const summary = ShopiCart.getSummary();
      if (summary.count === 0) return;

      const orderRef = 'SHP-' + Math.floor(100000 + Math.random() * 900000);
      alert(`🎉 Thank you for your order!\n\nOrder Ref: #${orderRef}\nItems: ${summary.count}\nTotal Paid: $${summary.total.toFixed(2)}\n\nYour items are being prepared for dispatch.`);
      ShopiCart.clear();
      window.location.href = '/account/#orders';
    });
  }

  // Initial render
  renderCart();

  // Listen for cart state changes
  window.addEventListener('shopi:cart-updated', renderCart);
});
