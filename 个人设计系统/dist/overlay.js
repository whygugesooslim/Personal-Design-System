import { PersonalDesign } from "./runtime.js";
/* One overlay instance owns state, focus, async work and exit. Shared stack only isolates active modal layers. */
(() => {
  const stack = [],
    inertStates = new Map();
  let scrollState = null,
    zIndex = 1000;
  function reconcile() {
    inertStates.forEach((value, node) => (node.inert = value));
    inertStates.clear();
    const modal = [...stack].reverse().find(entry => !entry.local);
    if (modal) {
      let child = modal.layer;
      while (child?.parentElement) {
        for (const sibling of child.parentElement.children)
          if (sibling !== child && !['SCRIPT', 'STYLE', 'LINK'].includes(sibling.tagName)) {
            inertStates.set(sibling, sibling.inert);
            sibling.inert = true;
          }
        if (child.parentElement === document.body) break;
        child = child.parentElement;
      }
      if (!scrollState) {
        const html = document.documentElement,
          body = document.body,
          gap = Math.max(0, innerWidth - html.clientWidth),
          padding = parseFloat(getComputedStyle(body).paddingRight) || 0;
        scrollState = {
          overflow: html.style.overflow,
          gutter: html.style.scrollbarGutter,
          padding: body.style.paddingRight
        };
        html.style.scrollbarGutter = 'auto';
        html.style.overflow = 'hidden';
        if (gap) body.style.paddingRight = padding + gap + 'px';
      }
    } else if (scrollState) {
      document.documentElement.style.overflow = scrollState.overflow;
      document.documentElement.style.scrollbarGutter = scrollState.gutter;
      document.body.style.paddingRight = scrollState.padding;
      scrollState = null;
    }
    for (const entry of stack.filter(e => e.local)) {
      const bg = entry.root.querySelector(':scope > .pds-overlay-viewport > [data-overlay-background]');
      if (bg && !inertStates.has(bg)) {
        inertStates.set(bg, bg.inert);
        bg.inert = true;
      }
    }
  }
  const top = target => [...stack].reverse().find(entry =>
    (!entry.local || entry.root.contains(target)) && entry.root.getClientRects().length);
  const remove = entry => {
    const i = stack.indexOf(entry);
    if (i >= 0) stack.splice(i, 1);
    reconcile();
  };
  PersonalDesign.register('overlay', '[data-pds-overlay]', (root, ctx, options) => {
    const trigger = root.querySelector(':scope > [data-overlay-trigger]'),
      layer = root.querySelector(':scope > .pds-overlay-viewport > [data-overlay-layer]'),
      panel = layer?.querySelector(':scope > [role=dialog]'),
      status = panel?.querySelector('[data-overlay-status]');
    if (!trigger || !layer || !panel || !status) throw new Error('浮层缺少入口、面板或状态位置');
    // Dynamic clones receive their own semantic IDs, without relying on demo IDs.
    const unique = PersonalDesign.uniqueId;
    unique(root, 'pds-overlay');
    const title = panel.querySelector('h3');
    trigger.setAttribute('aria-controls', unique(panel, 'pds-overlay-panel'));
    if (title) panel.setAttribute('aria-labelledby', unique(title, 'pds-overlay-title'));
    const entry = { root, layer, panel, local: root.hasAttribute('data-overlay-local') };
    if (root.dataset.pdsOverlay === 'drawer') {
      const sidebar = PersonalDesign.create('sidebar', panel, { drawer: root });
      ctx.cleanup(sidebar.destroy);
    }
    // Manual popovers preserve DOM ancestry, theme inheritance and the existing Esc stack.
    const topLayer = !entry.local && typeof layer.showPopover === 'function';
    const initialPopover = layer.getAttribute('popover');
    const initialWidth = layer.style.width,
      initialZIndex = layer.style.zIndex;
    function syncViewport() {
      if (!entry.local) layer.style.width = innerWidth + 'px';
    }
    let opened = false,
      timer = null,
      previous = null,
      pending = null,
      request = 0;
    const busyButtons = new Map();
    const focusable = () =>
      [...panel.querySelectorAll('button,a[href],input,select,textarea,[tabindex]')].filter(
        n => !n.disabled && n.tabIndex >= 0 && !n.closest('[hidden],[inert]') && n.getClientRects().length
      );
    const content = panel.querySelector('.pds-overlay-content');
    function syncContent() {
      if (!opened) return;
      const scrolling = content.scrollHeight > content.clientHeight + 1;
      content.tabIndex = scrolling ? 0 : -1;
      if (scrolling) {
        content.setAttribute('role', 'region');
        content.setAttribute('aria-label', PersonalDesign.message(root, 'overlay-content', '{title}内容', {
          title: title?.textContent || PersonalDesign.message(root, 'overlay', '浮层')
        }));
      } else {
        content.removeAttribute('role');
        content.removeAttribute('aria-label');
      }
    }
    const focusPanel = () => {
      syncContent();
      const target = panel.querySelector('[autofocus]');
      (target && !target.disabled ? target : focusable()[0] || panel).focus({ preventScroll: true });
    };
    function returnFocus() {
      const target = [previous, trigger].find(
        n => n?.isConnected && !n.disabled && !n.closest('[hidden],[inert]') && n.getClientRects().length
      );
      target?.focus({ preventScroll: true });
    }
    function clearWork() {
      request++;
      pending?.abort();
      pending = null;
      busyButtons.forEach((state, button) => {
        for (const [name, value] of Object.entries(state)) {
          if (value === null) button.removeAttribute(name);
          else button.setAttribute(name, value);
        }
      });
      busyButtons.clear();
      panel.removeAttribute('aria-busy');
    }
    function finish() {
      ctx.cancelTimer(timer);
      timer = null;
      if (!opened) {
        if (topLayer && layer.matches(':popover-open')) layer.hidePopover();
        layer.hidden = true;
        layer.dataset.state = 'closed';
      }
    }
    function state(open, reason = 'api', immediate = false) {
      if (!ctx.alive && !immediate) return false;
      open = Boolean(open);
      if (open === opened || (open && root.closest('[inert]'))) return false;
      ctx.cancelTimer(timer);
      timer = null;
      opened = open;
      if (open) {
        // A pointer click can activate a button without moving focus to it.
        previous = reason === 'trigger' || document.activeElement === document.body
          ? trigger : document.activeElement;
        status.hidden = true;
        status.textContent = '';
        layer.hidden = false;
        panel.inert = false;
        layer.setAttribute('aria-hidden', 'false');
        syncViewport();
        if (topLayer && layer.isConnected && !layer.matches(':popover-open')) {
          layer.setAttribute('popover', 'manual');
          layer.showPopover();
          if (!layer.matches(':popover-open')) layer.removeAttribute('popover');
        }
        void panel.offsetWidth;
        if (!entry.local) layer.style.zIndex = String(++zIndex);
        root.dataset.open = 'true';
        layer.dataset.state = 'open';
        trigger.setAttribute('aria-expanded', 'true');
        stack.push(entry);
        reconcile();
        focusPanel();
      } else {
        clearWork();
        root.dataset.open = 'false';
        layer.dataset.state = 'closing';
        trigger.setAttribute('aria-expanded', 'false');
        remove(entry);
        if (!entry.local || root.contains(document.activeElement)) returnFocus();
        panel.inert = true;
        layer.setAttribute('aria-hidden', 'true');
        if (immediate || PersonalDesign.reduced()) finish();
        else {
          const time = getComputedStyle(panel)
            .transitionDuration.split(',')
            .map(t => parseFloat(t) * (t.trim().endsWith('ms') ? 1 : 1000));
          timer = ctx.timeout(finish, Math.max(0, ...time) + 40);
        }
      }
      if (ctx.alive)
        root.dispatchEvent(new CustomEvent('pds:overlay', { bubbles: true, detail: { open, reason } }));
      return true;
    }
    async function run(action) {
      if (!ctx.alive || !opened || pending) return false;
      let response,
        handled = false;
      const controller = new AbortController(),
        id = ++request;
      const detail = {
        action,
        signal: controller.signal,
        respondWith(value) {
          if (handled) throw new Error('同一动作只能响应一次');
          handled = true;
          response = value;
        }
      };
      try {
        if (options.onAction) {
          handled = true;
          response = options.onAction(action, { root, signal: controller.signal });
        } else root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
        if (!handled) return false;
        if (!ctx.alive || !opened || id !== request) {
          controller.abort();
          return false;
        }
        pending = controller;
        panel.setAttribute('aria-busy', 'true');
        status.hidden = true;
        status.textContent = '';
        panel.querySelectorAll('[data-overlay-action]').forEach(b => {
          busyButtons.set(b, {
            'aria-disabled': b.getAttribute('aria-disabled'),
            'aria-busy': b.getAttribute('aria-busy')
          });
          b.setAttribute('aria-disabled', 'true');
          b.setAttribute('aria-busy', 'true');
        });
        const result = await response;
        if (!ctx.alive || id !== request || controller.signal.aborted) return false;
        clearWork();
        if (result !== false) state(false, 'action');
        return result !== false;
      } catch (error) {
        if (!ctx.alive || id !== request || controller.signal.aborted) return false;
        clearWork();
        status.textContent = error?.message || PersonalDesign.message(root, 'action-error', '操作未完成，请重试。');
        status.hidden = false;
        return false;
      }
    }
    root.dataset.open = 'false';
    layer.hidden = true;
    layer.dataset.state = 'closed';
    panel.inert = true;
    layer.setAttribute('aria-hidden', 'true');
    trigger.setAttribute('aria-expanded', 'false');
    ctx.on(root, 'click', e => {
      const target = e.target.closest('[data-overlay-trigger],[data-overlay-dismiss],[data-overlay-action]');
      if (
        !target ||
        target.closest('[data-pds-overlay]') !== root ||
        target.disabled ||
        target.getAttribute('aria-disabled') === 'true'
      )
        return;
      if (target.hasAttribute('data-overlay-trigger')) state(!opened, 'trigger');
      else if (opened && target.hasAttribute('data-overlay-dismiss'))
        state(false, target.dataset.overlayDismiss);
      else if (opened) run(target.dataset.overlayAction);
    });
    const dismissOnEscape = e => {
      if (e.key !== 'Escape' || e.defaultPrevented || e.isComposing || !opened || top(e.target) !== entry) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      state(false, 'escape');
    };
    ctx.on(root, 'keydown', dismissOnEscape);
    // Local panels leave Tab and shortcuts outside their subtree to the host.
    if (!entry.local) ctx.on(document, 'keydown', e => {
      if (!opened || top(e.target) !== entry) return;
      dismissOnEscape(e);
      if (e.key === 'Tab') {
        const list = focusable(),
          first = list[0],
          last = list.at(-1);
        if (!first) {
          e.preventDefault();
          panel.focus();
        } else if (e.shiftKey && (document.activeElement === first || document.activeElement === panel)) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && (document.activeElement === last || document.activeElement === panel)) {
          e.preventDefault();
          first.focus();
        }
      }
    });
    ctx.on(panel, 'pointerdown', () => {
      if (opened && top(panel) !== entry) {
        remove(entry);
        stack.push(entry);
        reconcile();
      }
    });
    if (!entry.local) ctx.on(document, 'focusin', e => {
      if (opened && top(e.target) === entry && !layer.contains(e.target)) focusPanel();
    });
    if (!entry.local)
      ctx.on(window, 'resize', () => {
        syncViewport();
        syncContent();
      });
    if ('ResizeObserver' in window) ctx.observe(new ResizeObserver(syncContent), panel);
    ctx.observe(new MutationObserver(syncContent), panel, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ['hidden']
    });
    const preference = matchMedia('(prefers-reduced-motion: reduce)');
    ctx.on(preference, 'change', () => {
      if (PersonalDesign.reduced()) finish();
    });
    ctx.observe(
      new MutationObserver(() => {
        if (PersonalDesign.reduced()) finish();
      }),
      document.documentElement,
      { attributes: true, attributeFilter: ['data-motion'] }
    );
    ctx.cleanup(() => {
      if (opened) state(false, 'destroy', true);
      clearWork();
      finish();
      remove(entry);
      layer.dataset.state = 'closed';
      layer.style.width = initialWidth;
      layer.style.zIndex = initialZIndex;
      if (topLayer) {
        if (initialPopover === null) layer.removeAttribute('popover');
        else layer.setAttribute('popover', initialPopover);
      }
    });
    return {
      open: () => state(true),
      close: reason => state(false, reason),
      getOpen: () => opened,
      getBusy: () => Boolean(pending),
      run
    };
  });
})();
