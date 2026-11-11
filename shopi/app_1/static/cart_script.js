function getCartCookie() {
  const name = "shopi_cart=";
  const cookies = document.cookie.split(";");
  for (let i = 0; i < cookies.length; i++) {
    const cookie = cookies[i].trim();
    if (cookie.indexOf(name) === 0) {
      try {
        return JSON.parse(decodeURIComponent(cookie.substring(name.length)));
      } catch (error) {
        return [];
      }
    }
  }
  return [];
}

function saveCartCookie(items) {
  document.cookie =
    "shopi_cart=" +
    encodeURIComponent(JSON.stringify(items)) +
    "; path=/; max-age=31536000";
}

function buildCartListFromDom() {
  return [...document.querySelectorAll(".cart-item")].map((card) => ({
    name: card.dataset.name,
    price: Number(card.dataset.price),
    color: card.dataset.color,
    image: card.dataset.image,
    qty: Number(card.dataset.qty || 1),
  }));
}

function updateSummary(items) {
  const itemCount = items.length;
  const subtotal = items.reduce(
    (sum, item) => sum + Number(item.price) * Number(item.qty || 1),
    0,
  );
  const shipping = itemCount > 0 ? 12 : 0;
  const total = subtotal + shipping;

  const countEl = document.querySelector(".cart-header span");
  if (countEl) {
    countEl.textContent = `${itemCount} item${itemCount === 1 ? "" : "s"}`;
  }

  const summarySpans = document.querySelectorAll(".summary-row span");
  if (summarySpans.length >= 6) {
    summarySpans[1].textContent = `$${subtotal.toFixed(2)}`;
    summarySpans[3].textContent = `$${shipping.toFixed(2)}`;
    document.querySelector(".summary-row.total span:last-child").textContent =
      `$${total.toFixed(2)}`;
  }
}

const currentCart = getCartCookie();
if (currentCart.length) {
  saveCartCookie(currentCart);
}

document.querySelectorAll(".remove-btn").forEach((button) => {
  button.addEventListener("click", function () {
    const item = button.closest(".cart-item");
    if (!item) return;

    item.remove();
    const remaining = buildCartListFromDom();
    saveCartCookie(remaining);
    updateSummary(remaining);

    if (!remaining.length) {
      const cartBox = document.querySelector(".cart-items");
      if (cartBox) {
        cartBox.innerHTML = "<p>Your cart is empty.</p>";
      }
    }
  });
});

updateSummary(buildCartListFromDom());
