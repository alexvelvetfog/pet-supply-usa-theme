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

  function selectThumb(root, btn) {
    var mainImg = root.querySelector('[data-pdp-main-image]');
    var thumbs = root.querySelectorAll('[data-pdp-thumb]');
    if (!mainImg || !btn) return;

    var src = btn.getAttribute('data-image-src');
    var srcset = btn.getAttribute('data-image-srcset');
    var alt = btn.getAttribute('data-image-alt') || '';
    if (src) mainImg.src = src;
    if (srcset) {
      mainImg.setAttribute('srcset', srcset);
    } else {
      mainImg.removeAttribute('srcset');
    }
    if (alt) mainImg.alt = alt;
    thumbs.forEach(function (t) {
      t.setAttribute('aria-current', t === btn ? 'true' : 'false');
    });
  }

  function initProductGallery(root) {
    var mainImg = root.querySelector('[data-pdp-main-image]');
    var thumbs = root.querySelectorAll('[data-pdp-thumb]');
    if (!mainImg || thumbs.length === 0) return;

    thumbs.forEach(function (btn) {
      if (btn.dataset.psuBound === '1') return;
      btn.dataset.psuBound = '1';
      btn.addEventListener('click', function () {
        selectThumb(root, btn);
      });
    });
  }

  function initQuantitySteppers(root) {
    root.querySelectorAll('[data-qty-stepper]').forEach(function (stepper) {
      if (stepper.dataset.psuBound === '1') return;
      var input = stepper.querySelector('input[type="number"]');
      var dec = stepper.querySelector('[data-qty-dec]');
      var inc = stepper.querySelector('[data-qty-inc]');
      if (!input) return;
      stepper.dataset.psuBound = '1';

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
    if (!jsonEl || !form || form.dataset.psuBound === '1') return;
    form.dataset.psuBound = '1';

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
    var availBadge = root.querySelector('[data-pdp-availability]');
    var addBtn = form.querySelector('[data-pdp-submit]');
    var stickyBtn = document.querySelector('[data-sticky-atc-btn]');
    var optionGroups = form.querySelectorAll('[data-option-position]');

    function updateAvailabilityUI(state) {
      var isAvailable = state === 'in_stock';
      var isUnavailable = state === 'unavailable';
      var inStockLabel = (availBadge && availBadge.getAttribute('data-in-stock-label')) || 'In Stock';
      var soldOutLabel = (availBadge && availBadge.getAttribute('data-sold-out-label')) || 'Sold Out';
      var unavailableLabel = (availBadge && availBadge.getAttribute('data-unavailable-label')) || 'Unavailable';
      var badgeLabel = isAvailable ? inStockLabel : (isUnavailable ? unavailableLabel : soldOutLabel);
      var btnLabel = isAvailable ? 'Add to Cart' : (isUnavailable ? unavailableLabel : soldOutLabel);

      if (availBadge) {
        availBadge.textContent = badgeLabel;
        availBadge.classList.toggle('badge--verified', isAvailable);
        availBadge.classList.toggle('badge--soldout', !isAvailable);
      }
      if (addBtn) {
        addBtn.disabled = !isAvailable;
        addBtn.textContent = btnLabel;
      }
      if (stickyBtn) {
        stickyBtn.disabled = !isAvailable;
        stickyBtn.textContent = btnLabel;
      }
      return badgeLabel;
    }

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

      if (!match) {
        if (idInput) idInput.value = '';
        updateAvailabilityUI('unavailable');
        if (window.PetSupplyA11y && window.PetSupplyA11y.announce) {
          window.PetSupplyA11y.announce('Selected combination is unavailable.');
        }
        return;
      }
      if (idInput) idInput.value = match.id;
      var priceText = formatMoney(match.price);
      if (priceEl) priceEl.textContent = priceText;
      if (stickyPriceEl) stickyPriceEl.textContent = priceText;
      if (skuEl && match.sku) skuEl.textContent = match.sku;

      var mainImg = root.querySelector('[data-pdp-main-image]');
      if (match.featured_media && match.featured_media.id) {
        var mediaBtn = root.querySelector('[data-pdp-thumb][data-media-id="' + match.featured_media.id + '"]');
        if (mediaBtn) {
          selectThumb(root, mediaBtn);
        } else if (mainImg && match.featured_image && match.featured_image.src) {
          mainImg.src = match.featured_image.src;
          mainImg.removeAttribute('srcset');
          mainImg.alt = match.featured_image.alt || match.title || mainImg.alt;
        }
      } else if (mainImg && match.featured_image && match.featured_image.src) {
        mainImg.src = match.featured_image.src;
        mainImg.removeAttribute('srcset');
        mainImg.alt = match.featured_image.alt || match.title || mainImg.alt;
      }

      var availableText = updateAvailabilityUI(match.available ? 'in_stock' : 'sold_out');

      if (window.PetSupplyA11y && window.PetSupplyA11y.announce) {
        window.PetSupplyA11y.announce('Selected ' + match.title + '. Price ' + priceText + '. ' + availableText + '.');
      }
    }

    optionGroups.forEach(function (group) {
      group.addEventListener('change', updateVariant);
    });

    if (stickyBtn && stickyBtn.dataset.psuBound !== '1') {
      stickyBtn.dataset.psuBound = '1';
      stickyBtn.addEventListener('click', function () {
        if (addBtn && !addBtn.disabled) {
          form.requestSubmit ? form.requestSubmit(addBtn) : form.submit();
        }
      });
    }
  }

  function initPdp(scope) {
    var rootScope = scope && scope.querySelectorAll ? scope : document;
    var sections = [];
    if (rootScope.matches && rootScope.matches('[data-pdp-section]')) {
      sections.push(rootScope);
    }
    Array.prototype.slice.call(rootScope.querySelectorAll('[data-pdp-section]')).forEach(function (el) {
      if (sections.indexOf(el) === -1) sections.push(el);
    });
    sections.forEach(function (root) {
      initProductGallery(root);
      initQuantitySteppers(root);
      initProductForm(root);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initPdp(document);
    });
  } else {
    initPdp(document);
  }

  document.addEventListener('shopify:section:load', function (event) {
    initPdp(event.target);
  });
})();
