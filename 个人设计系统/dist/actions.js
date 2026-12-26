import { PersonalDesign } from "./runtime.js";
/* Business callbacks are supplied by consumers. Overlay state stays in the common overlay controller. */
(() => {
  const commands = [],
    fabs = [],
    toasts = [];
  const unique = PersonalDesign.uniqueId;
  const duration = node =>
    Math.max(
      0,
      ...getComputedStyle(node)
        .transitionDuration.split(',')
        .map(t => parseFloat(t) * (t.trim().endsWith('ms') ? 1 : 1000))
    );
  PersonalDesign.register('command', '[data-pds-command]', (root, ctx) => {
    const input = root.querySelector('input[role=combobox]'),
      list = root.querySelector('[role=listbox]'),
      rows = [...list.querySelectorAll('[data-command]')],
      empty = root.querySelector('[data-command-empty]');
    let index = 0,
      composing = false;
    const overlay = () => PersonalDesign.get(root, 'overlay');
    unique(root, 'pds-command');
    input.setAttribute('aria-controls', unique(list, 'pds-command-list'));
    rows.forEach(b => unique(b, 'pds-command-option'));
    const shown = () => rows.filter(b => !b.closest('li').hidden && !b.disabled);
    function paint() {
      const visible = shown();
      index = Math.max(0, Math.min(index, visible.length - 1));
      rows.forEach(b => {
        const on = b === visible[index];
        b.setAttribute('aria-selected', String(on));
      });
      if (visible[index]) input.setAttribute('aria-activedescendant', visible[index].id);
      else input.removeAttribute('aria-activedescendant');
      empty.hidden = rows.some(b => !b.closest('li').hidden);
    }
    function filter() {
      if (!ctx.alive) return false;
      const query = input.value.trim().toLocaleLowerCase();
      rows.forEach(
        b =>
          (b.closest('li').hidden = !(b.textContent + ' ' + b.dataset.keywords)
            .toLocaleLowerCase()
            .includes(query))
      );
      index = 0;
      paint();
    }
    ctx.on(input, 'input', () => {
      if (!composing) filter();
    });
    ctx.on(input, 'compositionstart', () => (composing = true));
    ctx.on(input, 'compositionend', () => {
      composing = false;
      filter();
    });
    ctx.on(input, 'keydown', e => {
      if (composing || e.isComposing) return;
      const visible = shown();
      if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
        e.preventDefault();
        if (!visible.length) return;
        index =
          e.key === 'Home'
            ? 0
            : e.key === 'End'
              ? visible.length - 1
              : (index + (e.key === 'ArrowDown' ? 1 : -1) + visible.length) % visible.length;
        paint();
        visible[index].scrollIntoView({ block: 'nearest' });
      }
      if (e.key === 'Enter') {
        e.preventDefault();
        if (visible[index]) overlay().run(visible[index].dataset.command);
      }
    });
    ctx.on(root, 'click', e => {
      const button = e.target.closest('[data-command]');
      if (button && !button.disabled) overlay()?.run(button.dataset.command);
    });
    ctx.on(root, 'pointermove', e => {
      const button = e.target.closest('[data-command]'),
        i = shown().indexOf(button);
      if (i >= 0 && i !== index) {
        index = i;
        paint();
      }
    });
    ctx.on(root, 'pds:overlay', e => {
      if (e.target !== root) return;
      input.setAttribute('aria-expanded', String(e.detail.open));
      if (e.detail.open) {
        input.value = '';
        filter();
      } else composing = false;
    });
    const entry = { root };
    commands.push(entry);
    const owner = root.closest('.pds[data-pds-project]') || root;
    ctx.on(owner, 'keydown', e => {
      if (
        e.defaultPrevented ||
        e.isComposing ||
        e.target.closest?.('.pds[data-pds-project]') !== owner ||
        !root.dataset.shortcut ||
        !(e.ctrlKey || e.metaKey) ||
        e.key.toLowerCase() !== root.dataset.shortcut
      )
        return;
      const available = commands.filter(
        v =>
          v.root.closest('.pds[data-pds-project]') === owner &&
          v.root.dataset.shortcut === root.dataset.shortcut &&
          v.root.getClientRects().length &&
          !v.root.closest('[hidden],[inert]')
      );
      const target =
        available.find(v => v.root.contains(document.activeElement)) ||
        available.find(v => PersonalDesign.get(v.root, 'overlay')?.getOpen()) ||
        available.at(-1);
      if (target !== entry) return;
      e.preventDefault();
      const handle = overlay();
      if (handle?.getOpen()) handle.close('shortcut');
      else handle?.open();
    });
    ctx.cleanup(() => {
      commands.splice(commands.indexOf(entry), 1);
      composing = false;
      input.removeAttribute('aria-activedescendant');
    });
    filter();
    return { filter, getQuery: () => input.value };
  });
  PersonalDesign.register('toast', '[data-pds-toast]', (root, ctx) => {
    const surface = root.querySelector('[data-toast-surface]'),
      message = root.querySelector('[data-toast-message]'),
      progress = root.querySelector('.pds-toast-progress');
    let timer = null,
      exit = null,
      animation = null,
      opened = false,
      shownDuration = 0;
    const originalBottom = surface.style.bottom,
      entry = { root, surface, opened: () => opened };
    toasts.push(entry);
    function arrange() {
      let bottom = 16;
      for (const row of [...toasts].reverse()) {
        if (!row.opened() || row.root.hasAttribute('data-toast-local')) continue;
        row.surface.style.bottom = bottom + 'px';
        bottom += row.surface.offsetHeight + 8;
      }
    }
    function cancel() {
      ctx.cancelTimer(timer);
      timer = null;
      if (animation) {
        animation.cancel();
        animation = null;
      }
    }
    function finish() {
      ctx.cancelTimer(exit);
      exit = null;
      if (!opened) {
        surface.hidden = true;
        root.dataset.state = 'closed';
      }
    }
    function close(immediate = false) {
      if (!ctx.alive && !immediate) return false;
      cancel();
      ctx.cancelTimer(exit);
      exit = null;
      opened = false;
      root.dataset.open = 'false';
      root.dataset.state = 'closing';
      surface.setAttribute('aria-hidden', 'true');
      arrange();
      if (immediate || PersonalDesign.reduced()) finish();
      else exit = ctx.timeout(finish, duration(surface) + 40);
    }
    function show(text, { duration: ms = Number(root.dataset.duration) } = {}) {
      if (!ctx.alive) return false;
      if (!Number.isFinite(ms) || ms < 0 || ms > 600000) throw new Error('提示持续时间须在0至600000ms');
      cancel();
      ctx.cancelTimer(exit);
      exit = null;
      message.textContent = String(text);
      surface.hidden = false;
      surface.setAttribute('aria-hidden', 'false');
      if (!opened) {
        root.dataset.open = 'false';
        void surface.offsetWidth;
      }
      opened = true;
      shownDuration = ms;
      root.dataset.open = 'true';
      root.dataset.state = 'open';
      arrange();
      progress.hidden = ms === 0 || PersonalDesign.reduced();
      if (ms > 0) {
        if (!PersonalDesign.reduced())
          animation = progress.animate([{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], {
            duration: ms,
            easing: 'linear',
            fill: 'forwards'
          });
        timer = ctx.timeout(() => close(), ms);
      }
      root.dispatchEvent(
        new CustomEvent('pds:toast', { bubbles: true, detail: { message: String(text), duration: ms } })
      );
      return true;
    }
    root.dataset.open = 'false';
    root.dataset.state = 'closed';
    surface.hidden = true;
    root
      .querySelectorAll('[data-toast-trigger]')
      .forEach(b => ctx.on(b, 'click', () => show(message.textContent)));
    const settle = () => {
      if (PersonalDesign.reduced()) {
        if (animation) {
          animation.cancel();
          animation = null;
        }
        progress.hidden = true;
        if (!opened) finish();
      }
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', settle);
    ctx.observe(new MutationObserver(settle), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    if ('ResizeObserver' in window) ctx.observe(new ResizeObserver(arrange), surface);
    ctx.on(window, 'resize', arrange);
    ctx.cleanup(() => {
      close(true);
      toasts.splice(toasts.indexOf(entry), 1);
      surface.style.bottom = originalBottom;
      arrange();
    });
    return { show, close: () => close(), getOpen: () => opened, getDuration: () => shownDuration };
  });
  PersonalDesign.register('lightbox', '[data-pds-lightbox]', (root, ctx) => {
    const buttons = [...root.querySelectorAll('[data-lightbox-index]')],
      image = root.querySelector('[data-lightbox-image]'),
      caption = root.querySelector('[data-lightbox-caption]'),
      count = root.querySelector('[data-lightbox-count]'),
      status = root.querySelector('[data-lightbox-load]'),
      retry = root.querySelector('[data-lightbox-retry]'),
      previous = root.querySelector('[data-lightbox-prev]'),
      next = root.querySelector('[data-lightbox-next]');
    let selected = 0,
      loader = null,
      token = 0;
    const dialog = root.querySelector('[role=dialog]');
    const panelId = unique(dialog, 'pds-image-panel');
    buttons.forEach(b => {
      b.setAttribute('aria-haspopup', 'dialog');
      b.setAttribute('aria-controls', panelId);
      b.setAttribute('aria-expanded', 'false');
    });
    function cancel() {
      token++;
      if (loader) {
        loader.onload = null;
        loader.onerror = null;
        loader.src = '';
        loader = null;
      }
    }
    function load(index) {
      if (!ctx.alive) return false;
      cancel();
      selected = Math.max(0, Math.min(buttons.length - 1, Math.trunc(Number(index)) || 0));
      previous?.setAttribute('aria-disabled', String(selected === 0));
      next?.setAttribute('aria-disabled', String(selected === buttons.length - 1));
      if (root.dataset.open === 'true')
        buttons.forEach((b, i) => b.setAttribute('aria-expanded', String(i === selected)));
      const button = buttons[selected],
        id = token;
      image.removeAttribute('src');
      image.alt = button.dataset.alt;
      caption.textContent = button.dataset.caption || button.dataset.alt;
      count.textContent = selected + 1 + ' / ' + buttons.length;
      status.textContent = root.dataset.loadingLabel || '正在载入图片';
      status.hidden = false;
      if (document.activeElement === retry)
        root.querySelector('[data-overlay-dismiss=close]').focus({ preventScroll: true });
      retry.hidden = true;
      image.style.visibility = 'hidden';
      root.dataset.imageState = 'loading';
      loader = new Image();
      loader.onload = () => {
        if (!ctx.alive || id !== token) return;
        image.src = button.dataset.src;
        image.style.visibility = '';
        root.dataset.imageState = 'ready';
        status.hidden = true;
        retry.hidden = true;
        loader.onload = null;
        loader.onerror = null;
        loader = null;
      };
      loader.onerror = () => {
        if (!ctx.alive || id !== token) return;
        root.dataset.imageState = 'error';
        status.textContent = root.dataset.errorLabel || '图片未能加载，请重试。';
        status.hidden = false;
        retry.hidden = false;
        loader.onload = null;
        loader.onerror = null;
        loader = null;
      };
      loader.src = button.dataset.src;
      return true;
    }
    function navigate(delta) {
      const target = selected + delta;
      if (root.dataset.open !== 'true' || target < 0 || target >= buttons.length) return;
      load(target);
    }
    if (buttons.length > 1) {
      if (previous) ctx.on(previous, 'click', () => navigate(-1));
      if (next) ctx.on(next, 'click', () => navigate(1));
      ctx.on(dialog, 'keydown', e => {
        if (e.defaultPrevented || e.isComposing || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
        if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
        e.preventDefault();
        e.stopPropagation();
        navigate(e.key === 'ArrowLeft' ? -1 : 1);
      });
    }
    ctx.on(
      root,
      'click',
      e => {
        const b = e.target.closest('[data-lightbox-index]');
        if (b) load(b.dataset.lightboxIndex);
        if (e.target.closest('[data-lightbox-retry]')) {
          e.stopPropagation();
          load(selected);
        }
      },
      true
    );
    ctx.on(root, 'pds:overlay', e => {
      if (e.target !== root) return;
      buttons.forEach((b, i) => b.setAttribute('aria-expanded', String(e.detail.open && i === selected)));
      if (!e.detail.open) {
        cancel();
        root.dataset.imageState = 'closed';
      } else if (!['loading', 'ready', 'error'].includes(root.dataset.imageState)) load(selected);
    });
    ctx.cleanup(() => {
      cancel();
      image.removeAttribute('src');
      image.style.visibility = '';
    });
    return {
      load,
      open: index => {
        if (!ctx.alive) return false;
        load(index);
        return PersonalDesign.get(root, 'overlay')?.open();
      },
      close: () => (ctx.alive ? PersonalDesign.get(root, 'overlay')?.close() : false),
      getIndex: () => selected
    };
  });
  PersonalDesign.register('fab', '[data-pds-fab]', (root, ctx, options) => {
    const trigger = root.querySelector('[data-fab-trigger]'),
      list = root.querySelector('[data-fab-actions]'),
      buttons = [...list.querySelectorAll('[data-pds-action]')],
      status = root.querySelector('[data-fab-status]');
    let opened = false,
      exit = null,
      pending = null,
      request = 0;
    const entry = { root };
    list.append(status);
    fabs.push(entry);
    trigger.setAttribute('aria-controls', unique(list, 'pds-fab-actions'));
    buttons.forEach((b, i) => b.style.setProperty('--pds-fab-delay', (buttons.length - i) * 60 + 'ms'));
    function clear() {
      request++;
      pending?.abort();
      pending = null;
      list.removeAttribute('aria-busy');
      buttons.forEach(b => b.removeAttribute('aria-disabled'));
    }
    function finish() {
      ctx.cancelTimer(exit);
      exit = null;
      if (!opened) {
        list.hidden = true;
        root.dataset.state = 'closed';
      }
    }
    function state(open, reason = 'api', immediate = false) {
      if (!ctx.alive && !immediate) return false;
      open = Boolean(open);
      if (open === opened) return false;
      ctx.cancelTimer(exit);
      exit = null;
      opened = open;
      if (open) {
        list.hidden = false;
        list.inert = false;
        list.setAttribute('aria-hidden', 'false');
        status.hidden = true;
        root.dataset.open = 'false';
        void list.offsetWidth;
        root.dataset.open = 'true';
        root.dataset.state = 'open';
        trigger.setAttribute('aria-expanded', 'true');
      } else {
        clear();
        if (list.contains(document.activeElement)) trigger.focus({ preventScroll: true });
        root.dataset.open = 'false';
        root.dataset.state = 'closing';
        trigger.setAttribute('aria-expanded', 'false');
        list.inert = true;
        list.setAttribute('aria-hidden', 'true');
        if (immediate || PersonalDesign.reduced()) finish();
        else exit = ctx.timeout(finish, 360);
      }
      if (ctx.alive)
        root.dispatchEvent(new CustomEvent('pds:fab', { bubbles: true, detail: { open, reason } }));
      return true;
    }
    async function run(action) {
      if (!ctx.alive || !opened || pending) return false;
      const controller = new AbortController(),
        id = ++request;
      let response,
        handled = false;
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
        list.setAttribute('aria-busy', 'true');
        buttons.forEach(b => b.setAttribute('aria-disabled', 'true'));
        const result = await response;
        if (!ctx.alive || request !== id || controller.signal.aborted) return false;
        clear();
        if (result !== false) state(false, 'action');
        return result !== false;
      } catch (error) {
        if (!ctx.alive || request !== id || controller.signal.aborted) return false;
        clear();
        status.textContent = error?.message || '操作未完成，请重试。';
        status.hidden = false;
        return false;
      }
    }
    root.dataset.open = 'false';
    root.dataset.state = 'closed';
    list.hidden = true;
    list.inert = true;
    list.setAttribute('aria-hidden', 'true');
    trigger.setAttribute('aria-expanded', 'false');
    ctx.on(trigger, 'click', () => state(!opened, 'trigger'));
    ctx.on(list, 'click', e => {
      const b = e.target.closest('[data-pds-action]');
      if (b && !b.disabled) run(b.dataset.pdsAction);
    });
    ctx.on(root, 'keydown', e => {
      if (e.key === 'Escape' && opened) {
        e.preventDefault();
        e.stopPropagation();
        state(false, 'escape');
      }
      if (['ArrowUp', 'ArrowDown', 'Home', 'End'].includes(e.key) && opened) {
        e.preventDefault();
        const enabled = buttons.filter(b => !b.disabled),
          i = enabled.indexOf(document.activeElement),
          next =
            e.key === 'Home'
              ? 0
              : e.key === 'End'
                ? enabled.length - 1
                : i < 0
                  ? e.key === 'ArrowUp'
                    ? enabled.length - 1
                    : 0
                  : (i + (e.key === 'ArrowUp' ? -1 : 1) + enabled.length) % enabled.length;
        enabled[next]?.focus({ preventScroll: true });
      }
    });
    ctx.on(
      document,
      'pointerdown',
      e => {
        if (opened && !root.contains(e.target)) state(false, 'outside');
      },
      true
    );
    ctx.on(document, 'focusin', e => {
      if (opened && !root.contains(e.target)) state(false, 'focus-out');
    });
    const settle = () => {
      if (PersonalDesign.reduced() && !opened) finish();
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', settle);
    ctx.observe(new MutationObserver(settle), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.cleanup(() => {
      if (opened) state(false, 'destroy', true);
      clear();
      finish();
      fabs.splice(fabs.indexOf(entry), 1);
    });
    return {
      open: () => state(true),
      close: () => state(false),
      getOpen: () => opened,
      getBusy: () => Boolean(pending),
      run
    };
  });
})();
