/* Anchor, visibility, action and gesture each belong to the same scoped instance. */
(() => {
  const stack = [],
    watches = new WeakMap();
  function watch(entry, open) {
    const doc = entry.trigger.ownerDocument;
    let observer = watches.get(doc);
    if (open && !observer) {
      observer = new MutationObserver(() => {
        for (const item of [...stack]) {
          const t = item.trigger;
          if (t.ownerDocument === doc && (!t.isConnected || t.closest('[hidden],[inert]'))) item.hidden();
        }
      });
      observer.observe(doc.body, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ['hidden', 'inert']
      });
      watches.set(doc, observer);
    } else if (!open && observer && !stack.some(item => item.trigger.ownerDocument === doc)) {
      observer.disconnect();
      watches.delete(doc);
    }
  }
  const unique = PersonalDesign.uniqueId;
  const time = panel =>
    Math.max(
      0,
      ...getComputedStyle(panel)
        .transitionDuration.split(',')
        .map(v => parseFloat(v) * (v.trim().endsWith('ms') ? 1 : 1000))
    );
  PersonalDesign.register('anchored', '[data-pds-anchor]', (root, ctx, options) => {
    const kind = root.dataset.pdsAnchor,
      tip = kind === 'tooltip',
      press = kind === 'press',
      menu = press || kind === 'dropdown';
    const trigger = root.querySelector(':scope > [data-anchor-trigger]'),
      panel = root.querySelector(':scope > [data-anchor-panel]'),
      status = panel.querySelector('[data-anchor-status]');
    const native = typeof panel.showPopover === 'function';
    if (!native) panel.removeAttribute('popover');
    unique(root, 'pds-anchor');
    const panelId = unique(panel, 'pds-anchor-panel');
    const description = trigger.getAttribute('aria-describedby');
    if (tip) trigger.setAttribute('aria-describedby', panelId);
    else trigger.setAttribute('aria-controls', panelId);
    const boundary = root.hasAttribute('data-anchor-local')
      ? root.closest('.pds-anchor-preview') || root.parentElement
      : null;
    let opened = false,
      exit = null,
      delay = null,
      frame = null,
      holding = false,
      gesture = null,
      origin = null,
      until = 0,
      pending = null,
      request = 0,
      hovering = false,
      focused = false,
      suppressed = false;
    const entry = {
      root,
      trigger,
      close: () => state(false, 'outside'),
      hidden: () => state(false, 'anchor-hidden')
    };
    const items = () =>
      [...panel.querySelectorAll('[data-pds-action]')].filter(n => !n.disabled && !n.hidden);
    function release() {
      ctx.cancelTimer(delay);
      delay = null;
      if (holding && opened) until = Math.max(until, performance.now() + 320);
      holding = false;
      gesture = null;
      root.dataset.pressing = 'false';
    }
    function clearWork() {
      request++;
      pending?.abort();
      pending = null;
      panel.removeAttribute('aria-busy');
      items().forEach(b => {
        b.removeAttribute('aria-disabled');
        b.removeAttribute('aria-busy');
      });
    }
    function finish() {
      ctx.cancelTimer(exit);
      exit = null;
      if (opened) return;
      if (native && panel.matches(':popover-open')) panel.hidePopover();
      panel.hidden = true;
      root.dataset.state = 'closed';
    }
    function visibleBounds() {
      const v = window.visualViewport,
        viewport = {
          left: v?.offsetLeft || 0,
          top: v?.offsetTop || 0,
          right: (v?.offsetLeft || 0) + (v?.width || innerWidth),
          bottom: (v?.offsetTop || 0) + (v?.height || innerHeight)
        };
      if (!boundary) return viewport;
      const r = boundary.getBoundingClientRect();
      return {
        left: Math.max(viewport.left, r.left + boundary.clientLeft),
        top: Math.max(viewport.top, r.top + boundary.clientTop),
        right: Math.min(viewport.right, r.left + boundary.clientLeft + boundary.clientWidth),
        bottom: Math.min(viewport.bottom, r.top + boundary.clientTop + boundary.clientHeight)
      };
    }
    function anchorVisible(a) {
      let left = a.left,
        right = a.right,
        top = a.top,
        bottom = a.bottom;
      for (let node = trigger.parentElement; node && node !== document.body; node = node.parentElement) {
        const style = getComputedStyle(node),
          r = node.getBoundingClientRect();
        if (/auto|scroll|hidden|clip/.test(style.overflowX)) {
          left = Math.max(left, r.left + node.clientLeft);
          right = Math.min(right, r.left + node.clientLeft + node.clientWidth);
        }
        if (/auto|scroll|hidden|clip/.test(style.overflowY)) {
          top = Math.max(top, r.top + node.clientTop);
          bottom = Math.min(bottom, r.top + node.clientTop + node.clientHeight);
        }
      }
      return right > left && bottom > top;
    }
    function measure() {
      frame = null;
      if (!opened) return;
      const a = trigger.getBoundingClientRect(),
        b = visibleBounds(),
        pad = 8;
      if (
        !trigger.getClientRects().length ||
        !anchorVisible(a) ||
        trigger.closest('[hidden],[inert]') ||
        a.bottom <= b.top ||
        a.top >= b.bottom ||
        a.right <= b.left ||
        a.left >= b.right
      ) {
        state(false, 'anchor-hidden');
        return;
      }
      const availableWidth = Math.max(0, b.right - b.left - pad * 2),
        availableHeight = Math.max(0, b.bottom - b.top - pad * 2);
      if (availableWidth < 1 || availableHeight < 1) {
        state(false, 'no-space');
        return;
      }
      panel.style.maxWidth = availableWidth + 'px';
      panel.style.maxHeight = availableHeight + 'px';
      let w = panel.offsetWidth,
        h = panel.offsetHeight,
        left,
        top,
        side = (root.dataset.placement || 'top-start').split('-')[0],
        align = (root.dataset.placement || 'top-start').split('-')[1];
      const gap = tip ? 7 : 8;
      let point = origin ? { x: a.left + origin.x * a.width, y: a.top + origin.y * a.height } : null;
      if (point) {
        left = point.x + 14;
        top = point.y + 14;
        if (left + w > b.right - pad) left = point.x - w - 14;
        if (top + h > b.bottom - pad) top = point.y - h - 14;
      } else if (side === 'left' || side === 'right') {
        const roomLeft = a.left - b.left - pad - gap,
          roomRight = b.right - a.right - pad - gap;
        if (side === 'left' && roomLeft < w && roomRight > roomLeft) side = 'right';
        else if (side === 'right' && roomRight < w && roomLeft > roomRight) side = 'left';
        const room = side === 'left' ? roomLeft : roomRight;
        panel.style.maxWidth = Math.max(1, Math.min(availableWidth, room)) + 'px';
        w = panel.offsetWidth;
        h = panel.offsetHeight;
        left = side === 'left' ? a.left - w - gap : a.right + gap;
        top = a.top + (a.height - h) / 2;
      } else {
        const above = a.top - b.top - pad - gap,
          below = b.bottom - a.bottom - pad - gap;
        if (side === 'top' && above < h && below > above) side = 'bottom';
        else if (side === 'bottom' && below < h && above > below) side = 'top';
        panel.style.maxHeight = Math.max(1, Math.min(availableHeight, side === 'top' ? above : below)) + 'px';
        h = panel.offsetHeight;
        left = align === 'end' ? a.right - w : align === 'start' ? a.left : a.left + (a.width - w) / 2;
        top = side === 'top' ? a.top - h - gap : a.bottom + gap;
      }
      left = Math.max(b.left + pad, Math.min(b.right - pad - w, left));
      top = Math.max(b.top + pad, Math.min(b.bottom - pad - h, top));
      const actualLeft = left,
        actualTop = top;
      if (!native) {
        const parent = panel.offsetParent || root,
          r = parent.getBoundingClientRect();
        left -= r.left + parent.clientLeft - parent.scrollLeft;
        top -= r.top + parent.clientTop - parent.scrollTop;
        panel.style.position = 'absolute';
      }
      panel.style.left = left + 'px';
      panel.style.top = top + 'px';
      panel.dataset.side = point ? 'pointer' : side;
      const travel = kind === 'dropdown' ? 6 : 4;
      panel.style.setProperty(
        '--pds-anchor-shift-x',
        (side === 'left' ? travel : side === 'right' ? -travel : 0) + 'px'
      );
      panel.style.setProperty(
        '--pds-anchor-shift-y',
        (side === 'bottom' ? -travel : side === 'top' ? travel : 0) + 'px'
      );
      panel.style.transformOrigin =
        (point?.x ?? a.left + a.width / 2) -
        actualLeft +
        'px ' +
        ((point?.y ?? a.top + a.height / 2) - actualTop) +
        'px';
    }
    function schedule() {
      if (opened && frame === null) frame = ctx.frame(measure);
    }
    function state(open, reason = 'api', immediate = false) {
      if (!ctx.alive && !immediate) return false;
      open = Boolean(open);
      if (
        open &&
        (!trigger.isConnected ||
          trigger.disabled ||
          !trigger.getClientRects().length ||
          trigger.closest('[hidden],[inert]'))
      )
        return false;
      ctx.cancelTimer(delay);
      delay = null;
      if (open === opened) return false;
      ctx.cancelTimer(exit);
      exit = null;
      opened = open;
      root.dataset.open = String(open);
      root.dataset.state = open ? 'open' : 'closing';
      if (open) {
        stack.splice(stack.indexOf(entry), stack.includes(entry) ? 1 : 0);
        stack.push(entry);
        watch(entry, true);
        if (status) {
          status.hidden = true;
          status.textContent = '';
        }
        panel.hidden = false;
        panel.inert = false;
        panel.setAttribute('aria-hidden', 'false');
        root.dataset.open = 'false';
        if (native && !panel.matches(':popover-open')) panel.showPopover();
        measure();
        if (!opened) return false;
        void panel.offsetWidth;
        root.dataset.open = 'true';
        if (!tip) {
          trigger.setAttribute('aria-expanded', 'true');
          if (menu) items()[0]?.focus({ preventScroll: true });
          else
            (panel.querySelector('button,input,a[href],[tabindex="0"]') || panel).focus({
              preventScroll: true
            });
        }
      } else {
        const i = stack.indexOf(entry);
        if (i >= 0) stack.splice(i, 1);
        watch(entry, false);
        release();
        clearWork();
        if (!tip) trigger.setAttribute('aria-expanded', 'false');
        if (
          panel.contains(document.activeElement) &&
          reason !== 'outside-focus' &&
          reason !== 'outside-pointer' &&
          trigger.isConnected &&
          !trigger.closest('[hidden],[inert]')
        )
          trigger.focus({ preventScroll: true });
        panel.inert = true;
        panel.setAttribute('aria-hidden', 'true');
        if (immediate || PersonalDesign.reduced()) finish();
        else exit = ctx.timeout(finish, time(panel) + 40);
      }
      if (ctx.alive)
        root.dispatchEvent(new CustomEvent('pds:anchor', { bubbles: true, detail: { open, reason } }));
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
        if (!ctx.alive || !opened || request !== id) {
          controller.abort();
          return false;
        }
        pending = controller;
        panel.setAttribute('aria-busy', 'true');
        items().forEach(b => {
          b.setAttribute('aria-disabled', 'true');
          b.setAttribute('aria-busy', 'true');
        });
        if (status) status.hidden = true;
        const result = await response;
        if (!ctx.alive || request !== id || controller.signal.aborted) return false;
        clearWork();
        if (result !== false) state(false, 'action');
        return result !== false;
      } catch (error) {
        if (!ctx.alive || id !== request || controller.signal.aborted) return false;
        clearWork();
        if (status) {
          status.textContent = error?.message || '操作未完成，请重试。';
          status.hidden = false;
        }
        return false;
      }
    }
    root.dataset.open = 'false';
    root.dataset.pressing = 'false';
    root.dataset.state = 'closed';
    panel.hidden = true;
    panel.inert = true;
    panel.setAttribute('aria-hidden', 'true');
    if (!tip) trigger.setAttribute('aria-expanded', 'false');
    if (tip) {
      function engage() {
        if (suppressed) return;
        ctx.cancelTimer(delay);
        delay = ctx.timeout(() => state(true, 'hover'), 280);
      }
      ctx.on(trigger, 'pointerenter', () => {
        hovering = true;
        suppressed = false;
        engage();
      });
      ctx.on(trigger, 'pointerleave', () => {
        hovering = false;
        if (!focused) {
          ctx.cancelTimer(delay);
          state(false, 'leave');
        }
        suppressed = false;
      });
      ctx.on(trigger, 'focus', () => {
        focused = true;
        suppressed = false;
        state(true, 'focus');
      });
      ctx.on(trigger, 'blur', () => {
        focused = false;
        if (!hovering) state(false, 'blur');
      });
    } else if (press) {
      ctx.on(trigger, 'pointerdown', e => {
        if (e.button !== 0) return;
        release();
        state(false, 'restart');
        origin = null;
        holding = true;
        gesture = { id: e.pointerId, x: e.clientX, y: e.clientY };
        const r = trigger.getBoundingClientRect();
        origin = { x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height };
        root.dataset.pressing = 'true';
        delay = ctx.timeout(() => {
          delay = null;
          if (holding) {
            root.dataset.pressing = 'false';
            until = performance.now() + 420;
            state(true, 'press');
          }
        }, 550);
      });
      ctx.on(
        document,
        'pointermove',
        e => {
          if (
            holding &&
            e.pointerId === gesture?.id &&
            !opened &&
            Math.hypot(e.clientX - gesture.x, e.clientY - gesture.y) > 12
          )
            release();
        },
        true
      );
      ctx.on(trigger, 'pointerleave', () => {
        if (!opened) release();
      });
      ctx.on(document, 'pointerup', release, true);
      ctx.on(
        document,
        'pointercancel',
        () => {
          release();
          state(false, 'cancel');
        },
        true
      );
      ctx.on(trigger, 'contextmenu', e => e.preventDefault());
      ctx.on(trigger, 'dragstart', e => e.preventDefault());
      ctx.on(trigger, 'keydown', e => {
        if (e.key === 'Escape' && holding) {
          e.preventDefault();
          e.stopPropagation();
          release();
          state(false, 'escape');
          return;
        }
        if ((e.shiftKey && e.key === 'F10') || ['ContextMenu', 'Enter', ' '].includes(e.key)) {
          e.preventDefault();
          release();
          origin = null;
          until = 0;
          state(true, 'keyboard');
        }
      });
      ctx.on(trigger, 'click', e => {
        e.preventDefault();
      });
    } else
      ctx.on(trigger, 'click', () => {
        origin = null;
        state(!opened, 'trigger');
      });
    ctx.on(panel, 'click', e => {
      const button = e.target.closest('[data-pds-action]');
      if (!button || button.disabled) return;
      e.preventDefault();
      if (performance.now() < until) {
        e.stopImmediatePropagation();
        return;
      }
      run(button.dataset.pdsAction);
    });
    ctx.on(panel, 'keydown', e => {
      if (!menu) return;
      const list = items(),
        index = list.indexOf(document.activeElement);
      if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
        e.preventDefault();
        const next =
          e.key === 'Home'
            ? 0
            : e.key === 'End'
              ? list.length - 1
              : (index + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % list.length;
        list[next]?.focus({ preventScroll: true });
      }
      if (['Enter', ' '].includes(e.key)) {
        e.preventDefault();
        const action = e.target.closest('[data-pds-action]');
        if (action && !action.disabled) run(action.dataset.pdsAction);
      }
      if (e.key === 'Tab') {
        state(false, 'tab');
      }
    });
    ctx.on(
      document,
      'keydown',
      e => {
        if (e.key !== 'Escape' || stack.at(-1) !== entry || !opened) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        suppressed = true;
        state(false, 'escape');
      },
      true
    );
    ctx.on(
      document,
      'pointerdown',
      e => {
        if (opened && !root.contains(e.target)) state(false, 'outside-pointer');
      },
      true
    );
    ctx.on(document, 'focusin', e => {
      if (opened && !tip && !root.contains(e.target)) state(false, 'outside-focus');
    });
    ctx.on(document, 'scroll', schedule, true);
    ctx.on(window, 'resize', schedule);
    if (window.visualViewport) {
      ctx.on(visualViewport, 'resize', schedule);
      ctx.on(visualViewport, 'scroll', schedule);
    }
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver(schedule);
      ctx.observe(ro, trigger);
      ctx.observe(ro, panel);
      if (boundary) ctx.observe(ro, boundary);
    }
    const reduced = () => {
      if (PersonalDesign.reduced() && !opened) finish();
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', reduced);
    ctx.observe(new MutationObserver(reduced), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.cleanup(() => {
      release();
      if (opened) state(false, 'destroy', true);
      clearWork();
      finish();
      if (frame !== null) ctx.cancelFrame(frame);
      if (tip) {
        if (description === null) trigger.removeAttribute('aria-describedby');
        else trigger.setAttribute('aria-describedby', description);
      }
    });
    return {
      open: () => {
        origin = null;
        until = 0;
        return state(true);
      },
      close: reason => state(false, reason),
      getOpen: () => opened,
      getBusy: () => Boolean(pending),
      run,
      measure
    };
  });
})();
