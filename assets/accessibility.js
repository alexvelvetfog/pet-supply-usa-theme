/* ==========================================================================
   Pet Supply USA — Native Accessibility Core (Zero Overlays)
   Focus trap, Escape handling, aria-live announcements, sticky header offset,
   Trust Bar dismiss, and Dog/Cat pathway toggle.
   ========================================================================== */
(function () {
  'use strict';

  var FOCUSABLE_SELECTOR = [
    'a[href]',
    'button:not([disabled])',
    'input:not([disabled]):not([type="hidden"])',
    'select:not([disabled])',
    'textarea:not([disabled])',
    '[tabindex]:not([tabindex="-1"])'
  ].join(',');

  function getFocusable(container) {
    return Array.prototype.slice.call(container.querySelectorAll(FOCUSABLE_SELECTOR)).filter(function (el) {
      return !el.hasAttribute('hidden') && el.offsetParent !== null;
    });
  }

  function announce(message) {
    var region = document.getElementById('CartLiveRegion');
    if (!region || !message) return;
    region.textContent = '';
    window.setTimeout(function () {
      region.textContent = message;
    }, 30);
  }

  function createFocusTrap(dialogEl, options) {
    var opts = options || {};
    var backdropEl = opts.backdrop || null;
    var triggerEl = null;
    var isOpen = false;
    var onKeyDownBound = null;

    function setBackgroundInert(inertState) {
      var targets = document.querySelectorAll('.site-header, .trust-bar, #MainContent, .site-footer, .sticky-atc');
      targets.forEach(function (el) {
        if (el.contains(dialogEl)) return;
        if (inertState) {
          el.setAttribute('inert', '');
          el.setAttribute('aria-hidden', 'true');
        } else {
          el.removeAttribute('inert');
          el.removeAttribute('aria-hidden');
        }
      });
    }

    function open(trigger) {
      if (isOpen) return;
      isOpen = true;
      triggerEl = trigger || document.activeElement;
      if (triggerEl && triggerEl.hasAttribute('aria-expanded')) {
        triggerEl.setAttribute('aria-expanded', 'true');
      }

      if (backdropEl) backdropEl.hidden = false;
      dialogEl.hidden = false;
      setBackgroundInert(true);

      onKeyDownBound = function (event) {
        if (event.key === 'Escape') {
          event.preventDefault();
          close();
          return;
        }
        if (event.key !== 'Tab') return;

        var focusables = getFocusable(dialogEl);
        if (focusables.length === 0) {
          event.preventDefault();
          dialogEl.focus();
          return;
        }

        var first = focusables[0];
        var last = focusables[focusables.length - 1];

        if (event.shiftKey) {
          if (document.activeElement === first || !dialogEl.contains(document.activeElement)) {
            event.preventDefault();
            last.focus();
          }
        } else {
          if (document.activeElement === last || !dialogEl.contains(document.activeElement)) {
            event.preventDefault();
            first.focus();
          }
        }
      };

      document.addEventListener('keydown', onKeyDownBound);

      var initialFocus = opts.initialFocus || dialogEl.querySelector('[data-autofocus]') || getFocusable(dialogEl)[0] || dialogEl;
      window.requestAnimationFrame(function () {
        if (initialFocus && typeof initialFocus.focus === 'function') {
          initialFocus.focus();
        }
      });

      if (typeof opts.onOpen === 'function') opts.onOpen();
    }

    function close() {
      if (!isOpen) return;
      isOpen = false;
      dialogEl.hidden = true;
      if (backdropEl) backdropEl.hidden = true;
      setBackgroundInert(false);

      if (onKeyDownBound) {
        document.removeEventListener('keydown', onKeyDownBound);
        onKeyDownBound = null;
      }

      if (triggerEl) {
        if (triggerEl.hasAttribute && triggerEl.hasAttribute('aria-expanded')) {
          triggerEl.setAttribute('aria-expanded', 'false');
        }
        if (typeof triggerEl.focus === 'function') {
          triggerEl.focus();
        }
      }

      if (typeof opts.onClose === 'function') opts.onClose();
    }

    if (backdropEl) {
      backdropEl.addEventListener('click', close);
    }

    dialogEl.querySelectorAll('[data-drawer-close]').forEach(function (btn) {
      btn.addEventListener('click', close);
    });

    return {
      open: open,
      close: close,
      isOpen: function () { return isOpen; }
    };
  }

  function syncHeaderHeight() {
    var wrapper = document.querySelector('.site-header-wrapper');
    if (!wrapper) return;

    function update() {
      var h = Math.ceil(wrapper.getBoundingClientRect().height);
      if (h > 0) {
        document.documentElement.style.setProperty('--header-height', h + 'px');
      }
    }

    update();
    if ('ResizeObserver' in window) {
      var ro = new ResizeObserver(update);
      ro.observe(wrapper);
    } else {
      window.addEventListener('resize', update);
    }
  }

  function initTrustBar() {
    var bar = document.querySelector('[data-trust-bar]');
    if (!bar) return;

    try {
      if (window.sessionStorage.getItem('psu_trust_bar_dismissed') === '1') {
        bar.hidden = true;
        return;
      }
    } catch (e) {
      /* ignore storage errors */
    }

    var btn = bar.querySelector('[data-trust-bar-dismiss]');
    if (!btn) return;
    btn.addEventListener('click', function () {
      bar.hidden = true;
      try {
        window.sessionStorage.setItem('psu_trust_bar_dismissed', '1');
      } catch (e) {
        /* ignore storage errors */
      }
      syncHeaderHeight();
      announce('Announcement bar dismissed.');
    });
  }

  function initMobileMenu() {
    var drawer = document.getElementById('MobileMenuDrawer');
    var backdrop = document.getElementById('MobileMenuBackdrop');
    var trigger = document.querySelector('[data-mobile-menu-open]');
    if (!drawer || !trigger) return;

    var trap = createFocusTrap(drawer, { backdrop: backdrop });
    trigger.addEventListener('click', function () {
      trap.open(trigger);
    });
  }

  function initPetPathwayToggle(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var containers = [];
    if (scope.matches && scope.matches('[data-pet-pathway]')) {
      containers.push(scope);
    }
    Array.prototype.slice.call(scope.querySelectorAll('[data-pet-pathway]')).forEach(function (el) {
      if (containers.indexOf(el) === -1) containers.push(el);
    });

    containers.forEach(function (container) {
      var buttons = container.querySelectorAll('[data-pet-toggle]');
      var cards = container.querySelectorAll('[data-pet-card]');
      var grid = container.querySelector('.pathway-grid');

      buttons.forEach(function (btn) {
        if (btn.dataset.psuBound === '1') return;
        btn.dataset.psuBound = '1';
        btn.addEventListener('click', function () {
          var selected = btn.getAttribute('data-pet-toggle');
          buttons.forEach(function (b) {
            b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
          });
          if (grid) {
            grid.classList.toggle('pathway-grid--single', selected !== 'all');
          }
          cards.forEach(function (card) {
            var kind = card.getAttribute('data-pet-card');
            var show = selected === 'all' || kind === selected;
            card.hidden = !show;
            card.classList.toggle('pathway-card--highlighted', selected !== 'all' && kind === selected);
          });
          announce('Showing ' + (selected === 'all' ? 'dog and cat' : selected) + ' shopping pathways.');
        });
      });
    });
  }

  function initBrandMarquee(root) {
    var scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll('[data-brand-marquee-toggle]').forEach(function (btn) {
      if (btn.dataset.psuBound === '1') return;
      var targetId = btn.getAttribute('aria-controls');
      var marquee = targetId ? document.getElementById(targetId) : null;
      if (!marquee) return;

      btn.dataset.psuBound = '1';
      btn.addEventListener('click', function () {
        var paused = marquee.classList.toggle('is-paused');
        btn.setAttribute('aria-pressed', paused ? 'true' : 'false');
        btn.textContent = paused ? 'Play' : 'Pause';
        announce(paused ? 'Brand rotation paused.' : 'Brand rotation resumed.');
      });
    });
  }

  function initNavDropdowns(root) {
    var scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll('[data-nav-dropdown]').forEach(function (details) {
      if (details.dataset.psuBound === '1') return;
      details.dataset.psuBound = '1';
      details.addEventListener('toggle', function () {
        if (!details.open) return;
        document.querySelectorAll('[data-nav-dropdown][open]').forEach(function (other) {
          if (other !== details) other.open = false;
        });
      });
    });

    if (document.documentElement.dataset.psuNavDropdownGlobalBound === '1') return;
    document.documentElement.dataset.psuNavDropdownGlobalBound = '1';

    document.addEventListener('click', function (event) {
      document.querySelectorAll('[data-nav-dropdown][open]').forEach(function (details) {
        if (!details.contains(event.target)) {
          details.open = false;
        }
      });
    });

    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape') return;
      var openMenus = document.querySelectorAll('[data-nav-dropdown][open]');
      openMenus.forEach(function (details) {
        var summary = details.querySelector('summary');
        var hadFocus = details.contains(document.activeElement);
        details.open = false;
        if (hadFocus && summary && typeof summary.focus === 'function') {
          summary.focus();
        }
      });
    });
  }

  window.PetSupplyA11y = {
    announce: announce,
    createFocusTrap: createFocusTrap,
    syncHeaderHeight: syncHeaderHeight
  };

  function initAll() {
    syncHeaderHeight();
    initTrustBar();
    initMobileMenu();
    initNavDropdowns(document);
    initPetPathwayToggle(document);
    initBrandMarquee(document);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
  } else {
    initAll();
  }

  document.addEventListener('shopify:section:load', function (event) {
    syncHeaderHeight();
    initNavDropdowns(event.target);
    initPetPathwayToggle(event.target);
    initBrandMarquee(event.target);
  });
})();
