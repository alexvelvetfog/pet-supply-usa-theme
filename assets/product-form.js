/* ==========================================================================
   Pet Supply USA — Accessible PDP Form (Variants, Gallery, Qty, Sticky ATC)
   Announces variant price/availability updates via #CartLiveRegion.
   ========================================================================== */
(function () {
  'use strict';

  function formatMoney(cents) {
    var value = (Number(cents) || 0) / 100;
    return '$' + value.toFixed(2);
  }

  function initProductGallery(root) {
    var mainImg = root.querySelector('[data-pdp-main-image]');
    var thumbs = root.querySelectorAll('[data-pdp-thumb]');
    if (!mainImg || thumbs.length === 0) return;

    thumbs.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var src = btn.getAttribute('data-image-src');
        var alt = btn.getAttribute('data-image-alt') || '';
        if (src) mainImg.src = src;
        if (alt) mainImg.alt = alt;
        thumbs.forEach(function (t) {
          t.setAttribute('aria-current', t === btn ? 'true' : 'false');
        });
      });
    });
  }

  function initQuantitySteppers(root) {
    root.querySelectorAll('[data-qty-stepper]').forEach(function (stepper) {
      var input = stepper.querySelector('input[type="number"]');
      var dec = stepper.querySelector('[data-qty-dec]');
      var inc = stepper.querySelector('[data-qty-inc]');
      if (!input) return;

      function clamp(val) {
        var min = Number(input.getAttribute('min')) || 1;
        var parsed = parseInt(val, 10);
        return isNaN(parsed) || parsed < min ? min : parsed;
      }

      if (dec) {
        dec.addEventListener('click', function () {
          input.value = clamp(Number(input.value) - 1);
          input.dispatchEvent(new Event('change', { bubbles: true }));
        });
      }
      if (inc) {
        inc.addEventListener('click', function () {
          input.value = clamp(Number(input.value) + 1);
          input.dispatchEvent(new Event('change', { bubbles: true }));
        });
      }
    });
  }

  function initProductForm(root) {
    var jsonEl = root.querySelector('[data-product-variants-json]');
    var form = root.querySelector('[data-pdp-form]');
    if (!jsonEl || !form) return;

    var variants = [];
    try {
      variants = JSON.parse(jsonEl.textContent || '[]');
    } catch (e) {
      return;
    }

    var idInput = form.querySelector('input[name="id"]');
    var priceEl = root.querySelector('[data-pdp-price]');
    var stickyPriceEl = document.querySelector('[data-sticky-price]');
    var skuEl = root.querySelector('[data-pdp-sku]');
    var addBtn = form.querySelector('[data-pdp-submit]');
    var stickyBtn = document.querySelector('[data-sticky-atc-btn]');
    var optionGroups = form.querySelectorAll('[data-option-position]');

    function getSelectedOptions() {
      var selected = [];
      optionGroups.forEach(function (group) {
        var checked = group.querySelector('input[type="radio"]:checked');
        if (checked) selected.push(checked.value);
      });
      return selected;
    }

    function updateVariant() {
      var selected = getSelectedOptions();
      var match = variants.find(function (v) {
        return v.options.every(function (opt, idx) {
          return opt === selected[idx];
        });
      });

      if (!match) return;
      if (idInput) idInput.value = match.id;
      var priceText = formatMoney(match.price);
      if (priceEl) priceEl.textContent = priceText;
      if (stickyPriceEl) stickyPriceEl.textContent = priceText;
      if (skuEl && match.sku) skuEl.textContent = match.sku;

      var availableText = match.available ? 'In Stock' : 'Sold Out';
      if (addBtn) {
        addBtn.disabled = !match.available;
        addBtn.textContent = match.available ? 'Add to Cart' : 'Sold Out';
      }
      if (stickyBtn) {
        stickyBtn.disabled = !match.available;
        stickyBtn.textContent = match.available ? 'Add to Cart' : 'Sold Out';
      }

      if (window.PetSupplyA11y && window.PetSupplyA11y.announce) {
        window.PetSupplyA11y.announce('Selected ' + match.title + '. Price ' + priceText + '. ' + availableText + '.');
      }
    }

    optionGroups.forEach(function (group) {
      group.addEventListener('change', updateVariant);
    });

    if (stickyBtn) {
      stickyBtn.addEventListener('click', function () {
        if (addBtn && !addBtn.disabled) {
          form.requestSubmit ? form.requestSubmit(addBtn) : form.submit();
        }
      });
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-pdp-section]').forEach(function (root) {
      initProductGallery(root);
      initQuantitySteppers(root);
      initProductForm(root);
    });
  });
})();
