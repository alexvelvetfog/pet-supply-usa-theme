/* Pet Supply USA — Native Accessibility Core (Zero Overlays) */
(() => {
  'use strict';

  const FOCUSABLE = [
    'a[href]',
    'button:not([disabled])',
    'input:not([disabled]):not([type="hidden"])',
    'select:not([disabled])',
    'textarea:not([disabled])',
    '[tabindex]:not([tabindex="-1"])',
  ].join(',');

  const INERT_TARGETS = '.site-header, .trust-bar, #MainContent, .site-footer, .sticky-atc';
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const getFocusable = (container) =>
    $$(FOCUSABLE, container).filter((el) => !el.hasAttribute('hidden') && el.offsetParent !== null);

  const announce = (message) => {
    const region = document.getElementById('CartLiveRegion');
    if (!region || !message) return;
    region.textContent = '';
    setTimeout(() => {
      region.textContent = message;
    }, 30);
  };

  function createFocusTrap(dialogEl, options = {}) {
    const { backdrop = null, initialFocus, onOpen, onClose } = options;
    let triggerEl = null;
    let isOpen = false;
    let onKeyDown = null;

    const setBackgroundInert = (inert) => {
      $$(INERT_TARGETS).forEach((el) => {
        if (el.contains(dialogEl)) return;
        if (inert) {
          el.setAttribute('inert', '');
          el.setAttribute('aria-hidden', 'true');
        } else {
          el.removeAttribute('inert');
          el.removeAttribute('aria-hidden');
        }
      });
    };

    const close = () => {
      if (!isOpen) return;
      isOpen = false;
      dialogEl.hidden = true;
      if (backdrop) backdrop.hidden = true;
      setBackgroundInert(false);

      if (onKeyDown) {
        document.removeEventListener('keydown', onKeyDown);
        onKeyDown = null;
      }

      if (triggerEl) {
        if (triggerEl.hasAttribute?.('aria-expanded')) {
          triggerEl.setAttribute('aria-expanded', 'false');
        }
        triggerEl.focus?.();
      }
      onClose?.();
    };

    const open = (trigger) => {
      if (isOpen) return;
      isOpen = true;
      triggerEl = trigger || document.activeElement;
      if (triggerEl?.hasAttribute?.('aria-expanded')) {
        triggerEl.setAttribute('aria-expanded', 'true');
      }

      if (backdrop) backdrop.hidden = false;
      dialogEl.hidden = false;
      setBackgroundInert(true);

      onKeyDown = (event) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          close();
          return;
        }
        if (event.key !== 'Tab') return;

        const focusables = getFocusable(dialogEl);
        if (!focusables.length) {
          event.preventDefault();
          dialogEl.focus();
          return;
        }

        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        const active = document.activeElement;

        if (event.shiftKey && (active === first || !dialogEl.contains(active))) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && (active === last || !dialogEl.contains(active))) {
          event.preventDefault();
          first.focus();
        }
      };

      document.addEventListener('keydown', onKeyDown);

      const target =
        initialFocus ||
        dialogEl.querySelector('[data-autofocus]') ||
        getFocusable(dialogEl)[0] ||
        dialogEl;
      requestAnimationFrame(() => target?.focus?.());
      onOpen?.();
    };

    backdrop?.addEventListener('click', close);
    $$('[data-drawer-close]', dialogEl).forEach((btn) => btn.addEventListener('click', close));

    return { open, close, isOpen: () => isOpen };
  }

  function syncHeaderHeight() {
    const wrapper = document.querySelector('.site-header-wrapper');
    if (!wrapper) return;

    const update = () => {
      const h = Math.ceil(wrapper.getBoundingClientRect().height);
      if (h > 0) document.documentElement.style.setProperty('--header-height', `${h}px`);
    };

    update();
    if ('ResizeObserver' in window) {
      new ResizeObserver(update).observe(wrapper);
    } else {
      window.addEventListener('resize', update);
    }
  }

  function initTrustBar() {
    const bar = document.querySelector('[data-trust-bar]');
    if (!bar) return;

    try {
      if (sessionStorage.getItem('psu_trust_bar_dismissed') === '1') {
        bar.hidden = true;
        return;
      }
    } catch {
      /* ignore storage errors */
    }

    const btn = bar.querySelector('[data-trust-bar-dismiss]');
    btn?.addEventListener('click', () => {
      bar.hidden = true;
      try {
        sessionStorage.setItem('psu_trust_bar_dismissed', '1');
      } catch {
        /* ignore storage errors */
      }
      syncHeaderHeight();
      announce('Announcement bar dismissed.');
    });
  }

  function initMobileMenu() {
    const drawer = document.getElementById('MobileMenuDrawer');
    const trigger = document.querySelector('[data-mobile-menu-open]');
    if (!drawer || !trigger) return;

    const trap = createFocusTrap(drawer, {
      backdrop: document.getElementById('MobileMenuBackdrop'),
    });
    trigger.addEventListener('click', () => trap.open(trigger));
  }

  function initPetPathwayToggle(root = document) {
    const scope = root?.querySelectorAll ? root : document;
    const containers = scope.matches?.('[data-pet-pathway]')
      ? [scope, ...$$('[data-pet-pathway]', scope)]
      : $$('[data-pet-pathway]', scope);

    containers.forEach((container) => {
      const buttons = $$('[data-pet-toggle]', container);
      const cards = $$('[data-pet-card]', container);
      const grid = container.querySelector('.pathway-grid');

      buttons.forEach((btn) => {
        if (btn.dataset.psuBound === '1') return;
        btn.dataset.psuBound = '1';
        btn.addEventListener('click', () => {
          const selected = btn.getAttribute('data-pet-toggle');
          buttons.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
          grid?.classList.toggle('pathway-grid--single', selected !== 'all');
          cards.forEach((card) => {
            const kind = card.getAttribute('data-pet-card');
            const show = selected === 'all' || kind === selected;
            card.hidden = !show;
            card.classList.toggle('pathway-card--highlighted', selected !== 'all' && kind === selected);
          });
          announce(`Showing ${selected === 'all' ? 'dog and cat' : selected} shopping pathways.`);
        });
      });
    });
  }

  function initBrandMarquee(root = document) {
    const scope = root?.querySelectorAll ? root : document;
    $$('[data-brand-marquee-toggle]', scope).forEach((btn) => {
      if (btn.dataset.psuBound === '1') return;
      const targetId = btn.getAttribute('aria-controls');
      const marquee = targetId ? document.getElementById(targetId) : null;
      if (!marquee) return;

      btn.dataset.psuBound = '1';
      btn.addEventListener('click', () => {
        const paused = marquee.classList.toggle('is-paused');
        btn.setAttribute('aria-pressed', String(paused));
        btn.textContent = paused ? 'Play' : 'Pause';
        announce(paused ? 'Brand rotation paused.' : 'Brand rotation resumed.');
      });
    });
  }

  function initNavDropdowns(root = document) {
    const scope = root?.querySelectorAll ? root : document;
    $$('[data-nav-dropdown]', scope).forEach((details) => {
      if (details.dataset.psuBound === '1') return;
      details.dataset.psuBound = '1';
      details.addEventListener('toggle', () => {
        if (!details.open) return;
        $$('[data-nav-dropdown][open]').forEach((other) => {
          if (other !== details) other.open = false;
        });
      });
    });

    const docEl = document.documentElement;
    if (docEl.dataset.psuNavDropdownGlobalBound === '1') return;
    docEl.dataset.psuNavDropdownGlobalBound = '1';

    document.addEventListener('click', (event) => {
      $$('[data-nav-dropdown][open]').forEach((details) => {
        if (!details.contains(event.target)) details.open = false;
      });
    });

    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      $$('[data-nav-dropdown][open]').forEach((details) => {
        const hadFocus = details.contains(document.activeElement);
        details.open = false;
        if (hadFocus) details.querySelector('summary')?.focus?.();
      });
    });
  }

  window.PetSupplyA11y = { announce, createFocusTrap, syncHeaderHeight };

  const initAll = () => {
    syncHeaderHeight();
    initTrustBar();
    initMobileMenu();
    initNavDropdowns(document);
    initPetPathwayToggle(document);
    initBrandMarquee(document);
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
  } else {
    initAll();
  }

  document.addEventListener('shopify:section:load', (event) => {
    syncHeaderHeight();
    initNavDropdowns(event.target);
    initPetPathwayToggle(event.target);
    initBrandMarquee(event.target);
  });
})();
