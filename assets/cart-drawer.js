/* ==========================================================================
   Pet Supply USA — Accessible AJAX Cart Drawer
   Connects to window.PetSupplyA11y.FocusTrap & #CartLiveRegion.
   ========================================================================== */
(function () {
  'use strict';

  function formatMoney(cents) {
    return '$' + ((Number(cents) || 0) / 100).toFixed(2);
  }

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function initCartDrawer() {
    var drawer = document.getElementById('CartDrawer');
    var backdrop = document.getElementById('CartDrawerBackdrop');
    if (!drawer || !window.PetSupplyA11y) return;

    var trap = window.PetSupplyA11y.createFocusTrap(drawer, { backdrop: backdrop });
    var bodyEl = drawer.querySelector('[data-cart-drawer-body]');
    var drawerCountEl = drawer.querySelector('[data-cart-drawer-count]');
    var subtotalEl = drawer.querySelector('[data-cart-subtotal]');
    var checkoutLink = drawer.querySelector('[data-cart-checkout-link]');

    function updateHeaderCount(count) {
      document.querySelectorAll('[data-cart-count]').forEach(function (el) {
        el.textContent = count;
      });
      document.querySelectorAll('[data-cart-drawer-open]').forEach(function (btn) {
        btn.setAttribute('aria-label', 'Open shopping cart, ' + count + ' item' + (count === 1 ? '' : 's'));
      });
    }

    function renderCart(cart) {
      updateHeaderCount(cart.item_count);
      if (drawerCountEl) drawerCountEl.textContent = cart.item_count;
      if (subtotalEl) subtotalEl.textContent = formatMoney(cart.total_price);
      if (checkoutLink) checkoutLink.hidden = cart.item_count === 0;
      if (!bodyEl) return;

      if (cart.item_count === 0) {
        bodyEl.innerHTML =
          '<p class="text-muted">Your cart is currently empty.</p>' +
          '<a href="/collections/all" class="btn btn--primary btn--full" data-drawer-close>Continue shopping</a>';
        var closeLink = bodyEl.querySelector('[data-drawer-close]');
        if (closeLink) closeLink.addEventListener('click', function () { trap.close(); });
        return;
      }

      var html = cart.items.map(function (item, index) {
        var line = index + 1;
        var title = escapeHtml(item.product_title || item.title);
        var variant = item.variant_title && item.variant_title !== 'Default Title'
          ? '<p class="text-muted mb-0" style="font-size: 0.875rem;">' + escapeHtml(item.variant_title) + '</p>'
          : '';
        var img = item.image
          ? '<img src="' + escapeHtml(item.image) + '" alt="' + title + '" class="cart-item__img" width="72" height="72" loading="lazy">'
          : '<div class="cart-item__img" aria-hidden="true"></div>';
        var handle = escapeHtml(item.handle || '');
        var href = handle ? '/products/' + handle : escapeHtml(item.url || '/cart');

        return (
          '<div class="cart-item" data-cart-line="' + line + '">' +
            img +
            '<div>' +
              '<a href="' + href + '" class="cart-item__title">' + title + '</a>' +
              variant +
              '<p class="mb-0" style="font-weight: 700;">' + formatMoney(item.final_line_price) + '</p>' +
              '<div class="cart-item__controls">' +
                '<div class="qty-stepper">' +
                  '<button type="button" class="qty-stepper__btn" data-cart-qty-change data-line="' + line + '" data-qty="' + (item.quantity - 1) + '" data-title="' + title + '" aria-label="Decrease quantity for ' + title + '">&minus;</button>' +
                  '<span class="qty-stepper__input" style="display:inline-flex;align-items:center;justify-content:center;" aria-label="Current quantity">' + item.quantity + '</span>' +
                  '<button type="button" class="qty-stepper__btn" data-cart-qty-change data-line="' + line + '" data-qty="' + (item.quantity + 1) + '" data-title="' + title + '" aria-label="Increase quantity for ' + title + '">+</button>' +
                '</div>' +
                '<button type="button" class="btn btn--secondary" data-cart-qty-change data-line="' + line + '" data-qty="0" data-title="' + title + '" aria-label="Remove ' + title + '">Remove</button>' +
              '</div>' +
            '</div>' +
          '</div>'
        );
      }).join('');

      bodyEl.innerHTML = html;
      bindQuantityButtons();
    }

    function changeLine(line, qty, title) {
      var routes = window.PetSupplyRoutes || { cart_change_url: '/cart/change.js' };
      fetch(routes.cart_change_url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ line: Number(line), quantity: Number(qty) })
      })
        .then(function (res) {
          if (!res.ok) throw new Error('Cart update failed');
          return res.json();
        })
        .then(function (cart) {
          renderCart(cart);
          if (Number(qty) === 0) {
            window.PetSupplyA11y.announce('Removed ' + title + ' from your cart. Cart now has ' + cart.item_count + ' item(s).');
          } else {
            window.PetSupplyA11y.announce('Updated quantity for ' + title + ' to ' + qty + '. Cart subtotal is ' + formatMoney(cart.total_price) + '.');
          }
        })
        .catch(function () {
          window.PetSupplyA11y.announce('Could not update cart. Please try again.');
        });
    }

    function bindQuantityButtons() {
      drawer.querySelectorAll('[data-cart-qty-change]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          changeLine(
            btn.getAttribute('data-line'),
            btn.getAttribute('data-qty'),
            btn.getAttribute('data-title') || 'item'
          );
        });
      });
    }

    function addItem(variantId, quantity, title, trigger) {
      var routes = window.PetSupplyRoutes || { cart_add_url: '/cart/add.js', cart_js_url: '/cart.js' };
      fetch(routes.cart_add_url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ id: Number(variantId), quantity: Number(quantity) || 1 })
      })
        .then(function (res) {
          if (!res.ok) throw new Error('Add to cart failed');
          return fetch(routes.cart_js_url, { headers: { Accept: 'application/json' } });
        })
        .then(function (res) { return res.json(); })
        .then(function (cart) {
          renderCart(cart);
          trap.open(trigger);
          window.PetSupplyA11y.announce('Added ' + title + ' to your cart. Cart now has ' + cart.item_count + ' item(s).');
        })
        .catch(function () {
          window.PetSupplyA11y.announce('Could not add item to cart. Please try again.');
        });
    }

    document.querySelectorAll('[data-cart-drawer-open]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        trap.open(btn);
      });
    });

    document.addEventListener('click', function (event) {
      var quickBtn = event.target.closest('[data-quick-add]');
      if (!quickBtn) return;
      event.preventDefault();
      addItem(
        quickBtn.getAttribute('data-quick-add'),
        1,
        quickBtn.getAttribute('data-product-title') || 'item',
        quickBtn
      );
    });

    document.querySelectorAll('[data-cart-ajax-form]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        event.preventDefault();
        var idInput = form.querySelector('input[name="id"]');
        var qtyInput = form.querySelector('input[name="quantity"]');
        var submitBtn = form.querySelector('[data-pdp-submit]');
        var h1 = document.querySelector('h1');
        if (!idInput) return;
        addItem(
          idInput.value,
          qtyInput ? qtyInput.value : 1,
          h1 ? h1.textContent.trim() : 'item',
          submitBtn
        );
      });
    });

    bindQuantityButtons();
    window.PetSupplyCart = { open: trap.open, close: trap.close, render: renderCart };
  }

  document.addEventListener('DOMContentLoaded', initCartDrawer);
})();
