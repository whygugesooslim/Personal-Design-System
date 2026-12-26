/* Framework-free foundation. Explicit lifecycle; one controller per object. */
(() => {
  const release = '__PDS_RELEASE__';
  document.documentElement.dataset.pdsRelease = release;
  // Let the browser handle focus-visible. Escape after pointer use is not keyboard navigation.
  const html = document.documentElement;
  const modifiers = new Set([
    'Shift',
    'Control',
    'Alt',
    'Meta',
    'CapsLock',
    'Fn',
    'AltGraph',
    'Process',
    'Unidentified'
  ]);
  document.addEventListener(
    'pointerdown',
    () => {
      html.dataset.pdsFocus = 'pointer';
    },
    true
  );
  document.addEventListener(
    'keydown',
    e => {
      if (e.isComposing || modifiers.has(e.key)) return;
      if (e.key === 'Escape') {
        if (html.dataset.pdsFocus === 'pointer') html.dataset.pdsFocus = 'quiet';
      } else if (html.dataset.pdsFocus !== 'keyboard') {
        html.dataset.pdsFocus = 'keyboard';
      }
    },
    true
  );
  const definitions = new Map(),
    nodes = new WeakMap(),
    live = new Set();
  let serial = 0;
  const reduced = () =>
    matchMedia('(prefers-reduced-motion: reduce)').matches ||
    document.documentElement.dataset.motion === 'reduced';
  const matches = (root, selector) => [
    ...(root.matches?.(selector) ? [root] : []),
    ...root.querySelectorAll(selector)
  ];
  // Reuse one short-lived index per tree. Never retain IDs between mounts.
  let batch;
  function uniqueId(element, prefix) {
    const tree = element.getRootNode(),
      doc = element.ownerDocument,
      id = element.id;
    let counts = batch?.get(tree);
    if (batch && !counts) {
      counts = new Map();
      for (const node of matches(tree, '[id]')) counts.set(node.id, (counts.get(node.id) || 0) + 1);
      batch.set(tree, counts);
    }
    const used = name =>
      counts ? counts.has(name) : tree.getElementById?.(name) || tree.querySelector('#' + CSS.escape(name));
    const duplicate =
      id &&
      (counts ? counts.get(id) > 1 : matches(tree, '#' + CSS.escape(id)).some(node => node !== element));
    if (!id || duplicate || (tree !== doc && doc.getElementById(id))) {
      let next;
      do {
        next = prefix + '-' + ++serial;
      } while (used(next) || doc.getElementById(next));
      if (counts) {
        if (counts.has(id)) counts.set(id, counts.get(id) - 1);
        counts.set(next, 1);
      }
      element.id = next;
    }
    return element.id;
  }
  function scope() {
    let alive = true;
    const cleanups = [],
      timers = new Set(),
      frames = new Set();
    return {
      get alive() {
        return alive;
      },
      on(target, type, listener, options) {
        target.addEventListener(type, listener, options);
        cleanups.push(() => target.removeEventListener(type, listener, options));
      },
      observe(observer, target, options) {
        observer.observe(target, options);
        cleanups.push(() => observer.disconnect());
        return observer;
      },
      cleanup(fn) {
        cleanups.push(fn);
      },
      animate(target, frames, options) {
        const animation = target.animate(frames, options);
        cleanups.push(() => animation.cancel());
        return animation;
      },
      timeout(fn, ms) {
        const id = setTimeout(() => {
          timers.delete(id);
          if (alive) fn();
        }, ms);
        timers.add(id);
        return id;
      },
      cancelTimer(id) {
        clearTimeout(id);
        timers.delete(id);
      },
      frame(fn) {
        const id = requestAnimationFrame(t => {
          frames.delete(id);
          if (alive) fn(t);
        });
        frames.add(id);
        return id;
      },
      cancelFrame(id) {
        cancelAnimationFrame(id);
        frames.delete(id);
      },
      destroy() {
        if (!alive) return;
        alive = false;
        timers.forEach(clearTimeout);
        frames.forEach(cancelAnimationFrame);
        cleanups.reverse().forEach(fn => fn());
      }
    };
  }
  function register(id, selector, factory) {
    if (definitions.has(id)) throw new Error('材料已注册：' + id);
    definitions.set(id, { selector, factory });
  }
  function get(element, id) {
    return nodes.get(element)?.get(id)?.handle;
  }
  function create(id, element, options = {}) {
    const def = definitions.get(id);
    if (!def) throw new Error('未知材料：' + id);
    const existing = get(element, id);
    if (existing) return existing;
    const ctx = scope(),
      map = nodes.get(element) || new Map();
    nodes.set(element, map);
    const record = { element, id, handle: null };
    const destroy = () => {
      ctx.destroy();
      map.delete(id);
      live.delete(record);
    };
    try {
      record.handle = { ...def.factory(element, ctx, options), destroy };
    } catch (error) {
      destroy();
      throw error;
    }
    map.set(id, record);
    live.add(record);
    return record.handle;
  }
  function mount(root = document, accepts = () => true) {
    const parent = batch;
    batch = new WeakMap();
    try {
      const find = selector => matches(root, selector).filter(accepts);
      find('[data-pds-accordion],[data-pds-tabs]').forEach(el => {
        if (el.id) uniqueId(el, 'pds-group');
      });
      definitions.forEach((def, id) => find(def.selector).forEach(el => create(id, el)));
      return root;
    } finally {
      batch = parent;
    }
  }
  function destroy(root = document, accepts = () => true) {
    [...live]
      .filter(r => (r.element === root || root.contains(r.element)) && accepts(r.element))
      .reverse()
      .forEach(r => r.handle.destroy());
  }
  /* context-visibility:start */
  function setVisible(element, visible, { focus } = {}) {
    if (!element) return;
    if (!visible && element.contains(document.activeElement)) focus?.focus({ preventScroll: true });
    element.hidden = !visible;
  }
  /* context-visibility:end */
  register('disclosure', 'details.pds-disclosure,[data-pds-disclosure]', (element, ctx) => {
    const native = element.tagName === 'DETAILS';
    if (element.id) uniqueId(element, 'pds-disclosure');
    const trigger = native
      ? element.querySelector(':scope > summary')
      : element.querySelector('[data-disclosure-trigger]');
    const body = native
      ? element.querySelector(':scope > .pds-reveal-body')
      : element.querySelector('.pds-reveal-body');
    if (!trigger || !body) throw new Error('展开材料缺少入口或内容');
    const bodyId = uniqueId(body, 'pds-reveal');
    trigger.setAttribute('aria-controls', bodyId);
    let desired = native ? element.open : element.classList.contains('open'),
      retainingOpen = false,
      timer;
    const finish = () => {
      if (!desired) {
        retainingOpen = false;
        if (native) element.open = false;
      }
    };
    function setOpen(open, immediate = false) {
      if (!ctx.alive) return false;
      const changed = desired !== Boolean(open);
      ctx.cancelTimer(timer);
      desired = Boolean(open);
      retainingOpen = false;
      if (desired) {
        const group = element.closest('[data-pds-accordion="single"]');
        if (group)
          matches(group, '[data-pds-disclosure],details.pds-disclosure')
            .filter(other => other !== element && other.closest('[data-pds-accordion="single"]') === group)
            .forEach(other => get(other, 'disclosure')?.setOpen(false));
      }
      if (!desired && body.contains(document.activeElement)) trigger.focus({ preventScroll: true });
      body.inert = !desired;
      body.setAttribute('aria-hidden', String(!desired));
      trigger.setAttribute('aria-expanded', String(desired));
      if (native && desired && !element.open) {
        element.open = true;
        void body.offsetHeight;
      }
      if (!native) element.classList.toggle('open', desired);
      body.dataset.expanded = String(desired);
      if (changed)
        element.dispatchEvent(
          new CustomEvent('pds:disclosure', { bubbles: true, detail: { open: desired } })
        );
      if (!desired && native) {
        if (immediate || reduced()) {
          finish();
          return;
        }
        retainingOpen = element.open;
        const durations = getComputedStyle(body)
          .transitionDuration.split(',')
          .map(t => parseFloat(t) * (t.trim().endsWith('ms') ? 1 : 1000));
        const duration = Math.max(0, ...durations);
        if (!duration) finish();
        else timer = ctx.timeout(finish, duration + 50);
      }
    }
    body.dataset.expanded = String(desired);
    body.inert = !desired;
    body.setAttribute('aria-hidden', String(!desired));
    trigger.setAttribute('aria-expanded', String(desired));
    if (native) element.dataset.disclosureReady = 'true';
    ctx.on(trigger, 'click', e => {
      e.preventDefault();
      setOpen(!desired);
    });
    ctx.on(element, 'keydown', e => {
      if (e.key === 'Escape' && desired) {
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
      }
    });
    ctx.on(body, 'transitionend', e => {
      if (e.target === body && e.propertyName === 'grid-template-rows') finish();
    });
    if (native)
      ctx.on(element, 'toggle', () => {
        if (!retainingOpen && element.open !== desired) setOpen(element.open, true);
      });
    ctx.cleanup(() => {
      if (native) {
        element.open = desired;
        delete element.dataset.disclosureReady;
      }
    });
    return { setOpen, toggle: () => setOpen(!desired), getOpen: () => desired };
  });
  register('search', '[data-pds-search]', (field, ctx) => {
    const input = field.querySelector(':scope>input[type=search]');
    const button = field.querySelector(':scope>[data-search-clear]');
    if (!input || !button) throw new Error('搜索框需要输入和清空按钮');
    function clear() {
      if (input.disabled || input.readOnly || !input.value) return;
      input.focus({ preventScroll: true });
      input.value = '';
      input.dispatchEvent(new Event('input', { bubbles: true }));
    }
    ctx.on(button, 'click', clear);
    ctx.on(input, 'keydown', e => {
      if (e.key !== 'Escape' || e.defaultPrevented) return;
      if (e.isComposing) {
        e.stopPropagation();
        return;
      }
      if (!input.value || input.readOnly) return;
      e.preventDefault();
      e.stopPropagation();
      clear();
    });
    return { clear };
  });
  register('selection', '[data-pds-selection]', (group, ctx) => {
    const navigation = group.dataset.pdsSelection === 'navigation';
    const buttons = [...group.querySelectorAll(navigation ? ':scope > a' : ':scope > button')],
      indicator = group.querySelector('[data-indicator]');
    if (!buttons.length || !indicator) throw new Error('选择材料缺少选项或指示条');
    const segmented = group.dataset.pdsSelection === 'segment',
      attr = navigation ? 'aria-current' : segmented ? 'aria-checked' : 'aria-selected';
    const isCurrent = button =>
      navigation ? button.hasAttribute(attr) : button.getAttribute(attr) === 'true';
    const field = group.querySelector(':scope > [data-selection-value]');
    const initial = field?.dataset.defaultValue ?? buttons.find(b => isCurrent(b))?.dataset.value;
    const enabled = button => !button.matches(':disabled');
    const container = group.closest('[data-pds-tabs]') || group.parentElement;
    const panels = new Map();
    if (!segmented && !navigation)
      buttons.forEach(button => {
        const oldId = button.getAttribute('aria-controls');
        const panel = oldId ? container.querySelector('#' + CSS.escape(oldId)) : null;
        if (panel) {
          uniqueId(button, 'pds-tab');
          uniqueId(panel, 'pds-panel');
          button.setAttribute('aria-controls', panel.id);
          panel.setAttribute('aria-labelledby', button.id);
          panels.set(button, panel);
        }
      });
    // Content tabs share one readable surface: exit, replace, enter. No layout or skin changes.
    const surface = container.querySelector(':scope > .panes');
    const content =
      !segmented && surface && [...panels.values()].every(panel => panel.parentElement === surface)
        ? surface
        : null;
    const panelState = new Map(
      [...panels.values()].map(panel => [
        panel,
        { inert: panel.inert, hidden: panel.getAttribute('aria-hidden') }
      ])
    );
    let shown = null,
      desiredPanel = null,
      motion = null;
    function restorePanel(panel) {
      const state = panelState.get(panel);
      panel.inert = state.inert;
      if (state.hidden === null) panel.removeAttribute('aria-hidden');
      else panel.setAttribute('aria-hidden', state.hidden);
    }
    function cancelMotion() {
      if (motion) {
        motion.onfinish = null;
        motion.cancel();
        motion = null;
      }
    }
    function showPanel(panel) {
      panels.forEach(p => {
        p.hidden = p !== panel;
        restorePanel(p);
      });
      shown = panel;
    }
    function settleContent() {
      cancelMotion();
      showPanel(desiredPanel);
    }
    function fade(from, to, finish) {
      const style = getComputedStyle(content),
        value = style.getPropertyValue('--pds-feedback').trim();
      const duration = parseFloat(value) * (value.endsWith('ms') ? 1 : 1000) * Math.abs(to - from);
      if (!Number.isFinite(duration) || duration <= 0) {
        finish();
        return;
      }
      const animation = content.animate([{ opacity: from }, { opacity: to }], {
        duration,
        easing: style.getPropertyValue('--pds-ease').trim() || 'linear',
        fill: 'both'
      });
      motion = animation;
      animation.onfinish = () => {
        if (!ctx.alive || motion !== animation) return;
        motion = null;
        animation.cancel();
        finish();
      };
    }
    function changeContent(panel, immediate = false) {
      const opacity = content ? parseFloat(getComputedStyle(content).opacity) : 1;
      cancelMotion();
      desiredPanel = panel;
      if (
        !content ||
        immediate ||
        reduced() ||
        !panel ||
        !content.getClientRects().length ||
        typeof content.animate !== 'function'
      ) {
        showPanel(panel);
        return;
      }
      if (panel === shown) {
        restorePanel(panel);
        fade(opacity, 1, () => {});
        return;
      }
      if (shown) {
        shown.inert = true;
        shown.setAttribute('aria-hidden', 'true');
      }
      fade(opacity, 0, () => {
        showPanel(desiredPanel);
        fade(0, 1, () => {});
      });
    }
    // 62 的底板按小数像素对齐。反向时从屏幕上的位置接续，重排与首次挂载直接定位。
    let slide = null,
      slideTarget = '';
    function stopSlide() {
      if (slide) {
        slide.onfinish = null;
        slide.cancel();
        slide = null;
      }
    }
    function placeSegment(button, animate) {
      const box = group.getBoundingClientRect(),
        target = button.getBoundingClientRect();
      const style = getComputedStyle(group),
        inset = parseFloat(style.paddingLeft);
      const scale = box.width / parseFloat(style.width) || 1;
      // 弹层缩放期间去掉父级变换，并消除浮点误差引起的重复定位。
      const snap = value => Math.round(value * 64) / 64;
      const x = snap((target.left - box.left) / scale + group.scrollLeft - group.clientLeft - inset);
      const transform = 'translateX(' + x + 'px)',
        width = snap(target.width / scale) + 'px';
      if (slideTarget === transform + width) return;
      slideTarget = transform + width;
      const time = style.getPropertyValue('--pds-segment').trim();
      const duration = parseFloat(time) * (time.endsWith('ms') ? 1 : 1000);
      const ready = !group.closest('[data-pds-theme-picker]:not([data-theme-ready])');
      const moving =
        animate && ready && indicator.style.width && duration > 0 && !reduced() && indicator.animate;
      const live = moving && getComputedStyle(indicator);
      const start = live && { transform: live.transform, width: live.width };
      stopSlide();
      Object.assign(indicator.style, { transform, width });
      if (!start) return;
      const distance = x - new DOMMatrixReadOnly(start.transform).m41;
      if (Math.abs(distance) < 0.5) return;
      // 短行程按比例回弹，跨多项时最多用掉半侧留白。宽度只跟随目标，不反复伸缩。
      const over = Math.sign(distance) * Math.min(Math.abs(distance) * 0.02, inset / 2);
      slide = indicator.animate(
        [
          { ...start, easing: 'cubic-bezier(.24,.55,.26,1)' },
          {
            transform: 'translateX(' + (x + over) + 'px)',
            width,
            offset: 0.66,
            easing: 'cubic-bezier(.35,0,.25,1)'
          },
          { transform, width }
        ],
        { duration }
      );
      slide.onfinish = () => {
        slide = null;
      };
    }
    if (content || segmented) {
      const settle = segmented ? stopSlide : settleContent;
      const preference = matchMedia('(prefers-reduced-motion: reduce)');
      ctx.on(preference, 'change', () => {
        if (reduced()) settle();
      });
      ctx.observe(
        new MutationObserver(() => {
          if (reduced()) settle();
        }),
        document.documentElement,
        { attributes: true, attributeFilter: ['data-motion'] }
      );
      ctx.cleanup(settle);
    }
    if (!navigation) group.setAttribute('role', segmented ? 'radiogroup' : 'tablist');
    /* scroll-cue:start */
    function syncScrollFade() {
      if (!group.matches('.pds-tabs,.pds-content-tabs>.bar,.pds-content-segment')) return;
      const max = Math.max(0, group.scrollWidth - group.clientWidth),
        x = Math.max(0, Math.min(max, group.scrollLeft));
      const fade = parseFloat(getComputedStyle(group).getPropertyValue('--pds-space-4')) || 16;
      group.style.setProperty('--pds-edge-start', String(1 - Math.min(1, x / fade)));
      group.style.setProperty('--pds-edge-end', String(1 - Math.min(1, Math.max(0, max - x) / fade)));
    }
    /* scroll-cue:end */
    function measure(animate = false) {
      if (!ctx.alive) return;
      syncScrollFade(); /* scroll-cue:measure */
      const current = buttons.find(b => isCurrent(b));
      indicator.hidden = !current;
      if (!current) {
        stopSlide();
        return;
      }
      if (!group.getClientRects().length) return;
      if (segmented) return placeSegment(current, animate === true);
      indicator.style.width = current.offsetWidth + 'px';
      indicator.style.transform = 'translateX(' + current.offsetLeft + 'px)';
    }
    function select(target, focus = false, notify = true) {
      const button = typeof target === 'string' ? buttons.find(b => b.dataset.value === target) : target;
      if (!ctx.alive || !button || !buttons.includes(button) || !enabled(button)) return false;
      const changed = !isCurrent(button);
      if ([...panels.values()].some(p => p.contains(document.activeElement) && p !== panels.get(button)))
        focus = true;
      buttons.forEach(b => {
        const active = b === button;
        if (navigation) {
          if (active) b.setAttribute(attr, 'page');
          else b.removeAttribute(attr);
          b.tabIndex = 0;
        } else {
          b.setAttribute(attr, String(active));
          b.tabIndex = active ? 0 : -1;
        }
      });
      if (changed || !shown) changeContent(panels.get(button) || null, !shown);
      if (field) {
        field.value = button.dataset.value;
        field.disabled = false;
      }
      if (focus) {
        button.focus({ preventScroll: true });
        if (group.scrollWidth > group.clientWidth)
          group.scrollLeft = Math.max(0, Math.min(button.offsetLeft, group.scrollWidth - group.clientWidth));
      }
      measure(changed);
      if (changed && notify)
        group.dispatchEvent(
          new CustomEvent('pds:select', { bubbles: true, detail: { value: button.dataset.value } })
        );
      return true;
    }
    function refresh() {
      const current = buttons.find(b => isCurrent(b) && enabled(b)) || buttons.find(enabled);
      if (current) select(current, false, false);
      else {
        buttons.forEach(b => {
          b.tabIndex = -1;
          b.setAttribute(attr, 'false');
        });
        changeContent(null, true);
        if (field) {
          field.value = '';
          field.disabled = true;
        }
        measure();
      }
    }
    let navigationTimer;
    buttons.forEach(button => {
      if (navigation) {
        ctx.on(button, 'click', e => {
          if (
            e.defaultPrevented ||
            e.button !== 0 ||
            e.metaKey ||
            e.ctrlKey ||
            e.shiftKey ||
            e.altKey ||
            button.hasAttribute('download') ||
            (button.target && button.target !== '_self') ||
            new URL(button.href).origin !== location.origin ||
            reduced()
          )
            return;
          e.preventDefault();
          ctx.cancelTimer(navigationTimer);
          if (button.href === location.href) {
            select(button, false, false);
            return;
          }
          select(button, false, false);
          const raw = getComputedStyle(indicator).transitionDuration.split(',');
          const duration = Math.max(0, ...raw.map(v => parseFloat(v) * (v.trim().endsWith('ms') ? 1 : 1000)));
          navigationTimer = ctx.timeout(() => location.assign(button.href), duration);
        });
        return;
      }
      button.setAttribute('role', segmented ? 'radio' : 'tab');
      ctx.on(button, 'click', () => select(button));
      ctx.on(button, 'keydown', e => {
        const enabled = buttons.filter(b => !b.matches(':disabled')),
          i = enabled.indexOf(button);
        let next;
        if (['ArrowRight', 'ArrowDown'].includes(e.key)) next = enabled[(i + 1) % enabled.length];
        if (['ArrowLeft', 'ArrowUp'].includes(e.key))
          next = enabled[(i + enabled.length - 1) % enabled.length];
        if (e.key === 'Home') next = enabled[0];
        if (e.key === 'End') next = enabled.at(-1);
        if (next) {
          e.preventDefault();
          select(next, true);
        }
      });
    });
    ctx.on(group, 'scroll', syncScrollFade, { passive: true });
    refresh();
    if (navigation) {
      group.dataset.navigationReady = 'false';
      const active = buttons.find(isCurrent);
      if (
        active &&
        (active.offsetLeft < group.scrollLeft ||
          active.offsetLeft + active.offsetWidth > group.scrollLeft + group.clientWidth)
      ) {
        group.scrollLeft = Math.max(0, Math.min(active.offsetLeft, group.scrollWidth - group.clientWidth));
        measure();
      }
      ctx.frame(() =>
        ctx.frame(() => {
          group.dataset.navigationReady = 'true';
        })
      );
      ctx.on(window, 'pageshow', () => {
        ctx.cancelTimer(navigationTimer);
        select(initial, false, false);
      });
      ctx.cleanup(() => {
        delete group.dataset.navigationReady;
      });
    }
    if (field?.form)
      ctx.on(field.form, 'reset', e => {
        ctx.timeout(() => {
          if (!e.defaultPrevented) {
            select(initial, false, false);
            refresh();
          }
        }, 0);
      });
    ctx.observe(
      new MutationObserver(records => {
        if (records.some(r => buttons.includes(r.target))) refresh();
      }),
      group,
      { subtree: true, attributes: true, attributeFilter: ['disabled'] }
    );
    if ('ResizeObserver' in window) {
      const observer = ctx.observe(new ResizeObserver(measure), group);
      buttons.forEach(button => observer.observe(button));
    } else ctx.on(window, 'resize', measure);
    document.fonts?.ready.then(() => {
      if (ctx.alive) measure();
    });
    return { select, refresh, getValue: () => buttons.find(b => isCurrent(b))?.dataset.value };
  });
  /* theme-picker:start */
  register('theme', '[data-pds-theme-picker]:has(> [data-pds-selection="segment"])', (slot, ctx) => {
    const root = slot.closest('.pds[data-pds-project]');
    const group = slot.querySelector('[data-pds-selection="segment"]');
    if (!root || !group) throw new Error('主题选择器需要项目根和分段控件');
    const owned = !get(group, 'selection');
    const control = create('selection', group);
    if (owned) ctx.cleanup(control.destroy);
    const initial = group.querySelector('[data-selection-value]').dataset.defaultValue;
    const key = 'pds:theme:' + (slot.dataset.pdsThemePicker || root.dataset.pdsProject);
    group.querySelectorAll('button').forEach(button => {
      button.title = button.textContent;
    });
    function apply(name, save = false) {
      if (!ctx.alive || typeof name !== 'string' || !control.select(name, false, false)) return false;
      const changed = root.dataset.pdsTheme !== name;
      root.dataset.pdsTheme = name;
      if (save) {
        try {
          localStorage.setItem(key, name);
        } catch {
          /* This view still works without storage. */
        }
      }
      if (changed) {
        const fields = root.querySelectorAll('[data-pds-token-value]');
        if (fields.length) {
          const style = getComputedStyle(root);
          fields.forEach(field => {
            field.textContent = style.getPropertyValue('--pds-' + field.dataset.pdsTokenValue).trim();
          });
        }
        root.dispatchEvent(new CustomEvent('pds:theme', { detail: { value: name } }));
      }
      return true;
    }
    function restore() {
      try {
        const saved = localStorage.getItem(key);
        if (saved !== null) {
          if (apply(saved)) return;
          localStorage.removeItem(key);
        }
      } catch {
        /* Storage is optional. */
      }
      if (!apply(root.dataset.pdsTheme)) apply(initial);
    }
    ctx.on(group, 'pds:select', e => apply(e.detail.value, true));
    ctx.on(root, 'pds:theme', e => {
      if (control.getValue() !== e.detail.value) control.select(e.detail.value, false, false);
    });
    ctx.on(window, 'pageshow', e => {
      if (e.persisted) restore();
    });
    ctx.on(window, 'storage', e => {
      if (e.key === key && !apply(e.newValue)) apply(initial);
    });
    const form = group.closest('form');
    if (form) ctx.on(form, 'reset', () => ctx.timeout(() => apply(root.dataset.pdsTheme), 0));
    restore();
    ctx.frame(() =>
      ctx.frame(() => {
        slot.dataset.themeReady = '';
      })
    );
    ctx.cleanup(() => {
      delete slot.dataset.themeReady;
    });
    return { getValue: control.getValue, setTheme: name => apply(name, true) };
  });
  /* theme-picker:end */
  /* sidebar:start */
  register('sidebar', '[data-pds-sidebar]', (side, ctx) => {
    const shell = side.parentElement,
      project = side.closest('[data-pds-project]')?.dataset.pdsProject;
    const name = side.dataset.pdsSidebar || side.id || 'left';
    const key = 'pds:sidebar:' + (project || location.pathname) + ':' + name;
    const property = '--pds-rail-choice',
      original = shell.style.getPropertyValue(property);
    const edge = document.createElement('div');
    edge.className = 'pds-splitter';
    edge.tabIndex = 0;
    edge.setAttribute('role', 'separator');
    edge.setAttribute('aria-orientation', 'vertical');
    edge.setAttribute('aria-controls', uniqueId(side, 'pds-side'));
    edge.setAttribute('aria-label', side.getAttribute('aria-label') || '侧栏');
    side.append(edge);
    let drag = null,
      ratio = null;
    const width = () => side.getBoundingClientRect().width;
    function bounds() {
      const style = getComputedStyle(side);
      return [parseFloat(style.minWidth), parseFloat(style.maxWidth)];
    }
    function describe() {
      if (!width()) return;
      const [lo, hi] = bounds(),
        now = Math.round(width());
      edge.setAttribute('aria-valuemin', Math.round(lo));
      edge.setAttribute('aria-valuemax', Math.round(hi));
      edge.setAttribute('aria-valuenow', now);
      edge.setAttribute('aria-valuetext', now + ' 像素');
    }
    function apply(value) {
      if (ratio === value) return;
      side.dispatchEvent(new Event('pds:beforeresize'));
      ratio = value;
      shell.style.setProperty(property, value === null ? original : value + 'vw');
      side.dispatchEvent(new Event('pds:resize'));
    }
    function save() {
      try {
        if (ratio === null) localStorage.removeItem(key);
        else localStorage.setItem(key, String(ratio));
      } catch {
        /* The current layout remains usable without storage. */
      }
    }
    function move(next) {
      const [lo, hi] = bounds();
      const px = Math.max(lo, Math.min(next, hi));
      if (Number.isFinite(px)) apply((px * 100) / innerWidth);
    }
    function finish(commit) {
      if (!drag) return;
      const { id, previous } = drag;
      drag = null;
      if (edge.hasPointerCapture(id)) edge.releasePointerCapture(id);
      if (commit) save();
      else apply(previous);
    }
    function reset() {
      finish(false);
      apply(null);
      save();
    }
    ctx.on(edge, 'pointerdown', e => {
      if (drag || e.button !== 0 || !e.isPrimary) return;
      e.preventDefault();
      edge.setPointerCapture(e.pointerId);
      drag = { id: e.pointerId, x: e.clientX, start: width(), previous: ratio };
    });
    ctx.on(edge, 'pointermove', e => {
      if (drag?.id === e.pointerId) move(drag.start + e.clientX - drag.x);
    });
    ctx.on(edge, 'pointerup', e => {
      if (drag?.id === e.pointerId) finish(true);
    });
    for (const event of ['pointercancel', 'lostpointercapture']) {
      ctx.on(edge, event, e => {
        if (drag?.id === e.pointerId) finish(false);
      });
    }
    ctx.on(window, 'blur', () => finish(false));
    ctx.on(
      window,
      'keydown',
      e => {
        if (drag && e.key === 'Escape') {
          e.preventDefault();
          e.stopPropagation();
          finish(false);
        }
      },
      true
    );
    ctx.on(edge, 'dblclick', reset);
    ctx.on(edge, 'keydown', e => {
      if (drag || e.altKey || e.ctrlKey || e.metaKey) return;
      const step = e.shiftKey ? 32 : 8;
      const offsets = { ArrowLeft: -step, ArrowRight: step, Home: -Infinity, End: Infinity };
      if (e.key === 'Enter') reset();
      else if (Object.hasOwn(offsets, e.key)) {
        move(width() + offsets[e.key]);
        save();
      } else return;
      e.preventDefault();
      e.stopPropagation();
    });
    try {
      const value = Number(localStorage.getItem(key));
      if (value > 0 && value < 100) apply(value);
    } catch {
      /* Use the project default. */
    }
    ctx.on(window, 'resize', describe);
    ctx.observe(new ResizeObserver(describe), side);
    ctx.cleanup(() => {
      finish(false);
      shell.style.setProperty(property, original);
      edge.remove();
    });
    describe();
    return { reset };
  });
  register('title-scroll', '[data-pds-title-list]', (list, ctx) => {
    // Rows may be replaced after filtering. Keep only the current text in motion.
    let current, animation, hover, focus, oldTitle, delay;
    const selector = 'button,a[href],[data-pds-title-row]';
    function stop() {
      ctx.cancelTimer(delay);
      animation?.cancel();
      animation = null;
      if (!current) return;
      delete current.dataset.pdsReveal;
      if (oldTitle === null) current.removeAttribute('title');
      else current.title = oldTitle;
    }
    function reveal() {
      stop();
      if (!current?.clientWidth || current.scrollWidth <= current.clientWidth) return;
      const text = current.querySelector(':scope > span');
      if (!text || reduced()) {
        current.title = current.textContent;
        return;
      }
      delay = ctx.timeout(() => scrollText(text), 240);
    }
    function scrollText(text) {
      if (!current?.clientWidth || !current.contains(text)) return;
      current.dataset.pdsReveal = '';
      const distance = text.getBoundingClientRect().width - current.getBoundingClientRect().width;
      if (distance <= 0) {
        stop();
        return;
      }
      animation = text.animate(
        [{ transform: 'translateX(0)' }, { transform: 'translateX(-' + distance + 'px)' }],
        {
          duration: Math.max(650, distance * 26),
          easing: 'cubic-bezier(.22,.12,.78,.88)',
          fill: 'forwards'
        }
      );
    }
    const size = new ResizeObserver(reveal);
    function update() {
      const row = hover || focus;
      const next = row?.matches('.pds-title') ? row : row?.querySelector('.pds-title');
      if (next === current) return;
      size.disconnect();
      stop();
      current = next;
      if (!current) return;
      oldTitle = current.getAttribute('title');
      size.observe(current);
    }
    ctx.on(
      list,
      'pointerenter',
      e => {
        if (e.pointerType !== 'touch' && e.target.matches(selector)) {
          hover = e.target;
          update();
        }
      },
      true
    );
    ctx.on(
      list,
      'pointerleave',
      e => {
        if (e.target === hover) {
          hover = null;
          update();
        }
      },
      true
    );
    ctx.on(list, 'focusin', e => {
      if (document.documentElement.dataset.pdsFocus === 'keyboard' && e.target.matches(selector)) {
        hover = null;
        focus = e.target;
        update();
      }
    });
    ctx.on(list, 'focusout', e => {
      if (e.target === focus) {
        focus = null;
        update();
      }
    });
    ctx.on(list, 'pointerdown', () => {
      focus = null;
      update();
    });
    ctx.observe(
      new MutationObserver(changes => {
        if (hover && !list.contains(hover)) hover = null;
        if (focus && !list.contains(focus)) focus = null;
        update();
        if (current && changes.some(change => current.contains(change.target))) reveal();
      }),
      list,
      { childList: true, characterData: true, subtree: true }
    );
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', reveal);
    ctx.observe(new MutationObserver(reveal), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.cleanup(() => {
      size.disconnect();
      stop();
    });
    return { refresh: reveal };
  });
  /* sidebar:end */
  /* copy-feedback:start — stable action, one result line and cancellable completion. */
  register('copy-feedback', '[data-pds-copy]', (button, ctx) => {
    const group = button.closest('[data-pds-copy-group]') || button.parentElement;
    const status = document.createElement('span');
    status.className = 'pds-copy-status';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    group.append(status);
    let request = 0,
      timer;
    ctx.cleanup(() => {
      request++;
      status.remove();
    });
    return {
      async copy(text) {
        const current = ++request;
        ctx.cancelTimer(timer);
        status.textContent = '';
        let success;
        try {
          await navigator.clipboard.writeText(text);
          success = true;
        } catch {
          success = false;
        }
        if (ctx.alive && current === request) {
          status.textContent = success ? '已复制到剪贴板' : '未能复制，请重试。';
          status.dataset.result = success ? 'success' : 'error';
          if (success)
            timer = ctx.timeout(() => {
              status.textContent = '';
              delete status.dataset.result;
            }, 3200);
        }
        return success;
      }
    };
  });
  async function copy(text, button) {
    if (button) return create('copy-feedback', button).copy(text);
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return false;
    }
  }
  /* copy-feedback:end */
  function replay(element, className = 'run') {
    element.classList.remove(className);
    void element.offsetWidth;
    element.classList.add(className);
  }
  // Quiet native scrollbar policy shares this root's lifecycle; no synthetic wheel/drag implementation.
  register('quiet-scrollbars', '.pds', (root, ctx) => {
    const owner = root === document.body || root === html;
    const active = new Map();
    const initialEdge = html.getAttribute('data-pds-scroll-edge');
    const initialInk = html.style.getPropertyValue('--pds-scrollbar-thumb');
    let edge = initialEdge === 'true';

    function restore(node, entry) {
      ctx.cancelTimer(entry.timer);
      if (entry.previous === null) node.removeAttribute('data-pds-scrolling');
      else node.setAttribute('data-pds-scrolling', entry.previous);
      active.delete(node);
    }
    function paintPageInk() {
      const ink = getComputedStyle(root).getPropertyValue('--pds-control-line').trim();
      if (html.style.getPropertyValue('--pds-scrollbar-thumb') !== ink)
        html.style.setProperty('--pds-scrollbar-thumb', ink);
    }
    function activity(node) {
      if (!ctx.alive || !node) return;
      let entry = active.get(node);
      if (!entry) {
        if (node.scrollHeight <= node.clientHeight + 1 && node.scrollWidth <= node.clientWidth + 1) return;
        entry = { previous: node.getAttribute('data-pds-scrolling') };
        active.set(node, entry);
        if (node === html) paintPageInk();
        node.setAttribute('data-pds-scrolling', 'true');
      } else ctx.cancelTimer(entry.timer);
      entry.timer = ctx.timeout(() => restore(node, entry), 700);
    }
    ctx.on(
      root,
      'scroll',
      e => {
        if (e.target.closest?.('.pds') === root) activity(e.target);
      },
      true
    );
    if (owner) {
      let frame = null,
        x = 0,
        y = 0;
      function setEdge(value) {
        if (edge === value) return;
        edge = value;
        if (edge) paintPageInk();
        html.setAttribute('data-pds-scroll-edge', String(edge));
      }
      function leave() {
        if (frame !== null) ctx.cancelFrame(frame);
        frame = null;
        setEdge(false);
      }
      function measure() {
        frame = null;
        // Skip document layout reads away from both native scrollbars.
        if (x < innerWidth - 32 && y < innerHeight - 32) return setEdge(false);
        const vertical = x >= html.clientWidth - 12 && html.scrollHeight > html.clientHeight + 1;
        const horizontal = y >= html.clientHeight - 12 && html.scrollWidth > html.clientWidth + 1;
        setEdge(vertical || horizontal);
      }
      ctx.on(
        document,
        'scroll',
        e => {
          if (e.target === document) activity(html);
        },
        true
      );
      ctx.on(root, 'pointermove', e => {
        if (e.pointerType !== 'mouse') return leave();
        x = e.clientX;
        y = e.clientY;
        if (frame === null) frame = ctx.frame(measure);
      });
      ctx.on(root, 'pointerleave', leave);
      ctx.on(window, 'blur', leave);
      ctx.on(window, 'resize', leave);
      ctx.on(root, 'pds:theme', () => {
        if (edge || active.has(html)) paintPageInk();
      });
    }
    ctx.cleanup(() => {
      for (const [node, entry] of active) restore(node, entry);
      if (!owner) return;
      if (initialEdge === null) html.removeAttribute('data-pds-scroll-edge');
      else html.setAttribute('data-pds-scroll-edge', initialEdge);
      if (initialInk) html.style.setProperty('--pds-scrollbar-thumb', initialInk);
      else html.style.removeProperty('--pds-scrollbar-thumb');
    });
    return { getActive: () => active.size };
  });
  // 只在调用时读取实际页面。不注入节点，不改变选择或播放状态。
  /* check-geometry:start */
  function checkGeometry(root = document, cases = null) {
    const filter = cases == null ? null : new Set(typeof cases === 'string' ? [cases] : cases);
    const wanted = id => !filter || filter.has(id);
    const forced = matchMedia('(forced-colors: active)').matches;
    const settled = el => !el.getAnimations().some(a => a.playState === 'running');
    const colorMatches = (actual, expected) => {
      const hex = /^#([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(expected);
      return (
        !hex ||
        actual ===
          'rgb(' +
            hex
              .slice(1)
              .map(x => parseInt(x, 16))
              .join(', ') +
            ')'
      );
    };
    const issues = [],
      warnings = [],
      pending = [],
      profiles = CSS.supports('corner-shape:superellipse(1.375)');
    const near = (a, b) => Math.abs(a - b) < 0.08;
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const px = v => parseFloat(v) * (v.endsWith('rem') ? rem : v.endsWith('vw') ? innerWidth / 100 : 1);
    const radius = ['TopLeft', 'TopRight', 'BottomLeft', 'BottomRight'];
    // WebKit serializes the round keyword as superellipse(1). Keep the same radius and gap checks.
    const rounded = (style, height) =>
      (!profiles || style.cornerShape === 'round' || style.cornerShape === 'superellipse(1)') &&
      radius.every(key => {
        const r = style['border' + key + 'Radius'];
        return parseFloat(r) >= (r.endsWith('%') ? 50 : height / 2);
      });
    // 普通分段控件用实际遮盖关系复核。图片、渐变等复杂底图留给目检。
    const luminance = color => {
      const mixed = /^color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)\)$/.exec(color);
      const rgb = mixed || /^rgb\(([\d.]+), ([\d.]+), ([\d.]+)\)$/.exec(color);
      if (!rgb) return null;
      return rgb.slice(1).reduce((sum, n, i) => {
        const c = mixed ? Number(n) : n / 255;
        return sum + [0.2126, 0.7152, 0.0722][i] * (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
      }, 0);
    };
    const contrast = (a, b) =>
      a == null || b == null ? null : (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    function surface(node) {
      for (; node; node = node.parentElement) {
        const s = getComputedStyle(node);
        if (s.backgroundImage !== 'none') return null;
        if (s.backgroundColor !== 'rgba(0, 0, 0, 0)') return luminance(s.backgroundColor);
      }
      return 1;
    }
    const controls = [
      wanted('U32') &&
        '.pds-button,.pds-demo .btn,.pds-field,.pds-input:not(textarea),.pds-select,.pds-tabs>button,.pds-content-tabs>.bar>button',
      wanted('U33') && '.pds-switch-track',
      wanted('U34') && '.pds-field:has(>input[type=search]),input[type=search]:not(.pds-field>input)',
      (wanted('U32') || wanted('U35')) && '[data-pds-selection="segment"]'
    ]
      .filter(Boolean)
      .join(',');
    let checked = 0;
    for (const el of controls ? matches(root, controls) : []) {
      const scope = el.closest('.pds');
      if (
        !scope ||
        !el.getClientRects().length ||
        el.closest('.pds-field>*') ||
        el.checkVisibility?.({ visibilityProperty: true }) === false
      )
        continue;
      const label = el.closest('label')?.querySelector('input');
      const search = el.querySelector(':scope>input[type=search]');
      const name =
        el.id ||
        el.getAttribute('aria-label') ||
        search?.getAttribute('aria-label') ||
        label?.id ||
        label?.getAttribute('aria-label') ||
        el.textContent.trim().slice(0, 30) ||
        el.className;
      const kind = el.matches('.pds-switch-track')
        ? 'U33'
        : search || el.matches('input[type=search]')
          ? 'U34'
          : el.dataset.pdsSelection === 'segment'
            ? 'U35'
            : 'U32';
      const fail = (reason, id = kind) => {
        if (wanted(id)) issues.push({ id, control: name, reason });
      };
      const style = getComputedStyle(el),
        box = el.getBoundingClientRect();
      const track = el.matches('.pds-switch-track'),
        picker = !!el.closest('[data-pds-theme-picker]');
      const base = getComputedStyle(scope),
        token = key => base.getPropertyValue('--pds-' + key).trim();
      const height = token('button-height');
      checked++;
      if (el.matches('input[type=search]')) {
        fail('搜索须复用完整的白底搜索框');
        continue;
      }
      const concentric = (other, gap) =>
        style.cornerShape === other.cornerShape &&
        radius.every(key => {
          const prop = 'border' + key + 'Radius';
          return near(parseFloat(style[prop]) - parseFloat(other[prop]), gap);
        });
      if (el.matches('.pds-field')) {
        const button = el.querySelector(':scope > .pds-button:last-child');
        const visible =
          !!button?.getClientRects().length &&
          button.checkVisibility?.({ visibilityProperty: true }) !== false;
        if (search && wanted('U34')) {
          if (
            !el.matches('.pds-search[data-pds-search]') ||
            !button?.matches('button[data-search-clear]') ||
            !el.querySelector(':scope>.pds-icon')
          )
            fail('搜索框缺少共用结构、图标或清空按钮');
          if (!forced) {
            if (style.backgroundColor !== 'rgb(255, 255, 255)' || surface(search) !== 1)
              fail('搜索框在两套主题和聚焦时都应为纯白底');
            if (
              !el.matches(':focus-within,:hover') &&
              settled(el) &&
              (parseFloat(style.borderTopWidth) < 1 ||
                !colorMatches(style.borderTopColor, token('search-line')))
            )
              fail('搜索框静息边线应使用 search-line');
          }
          if (visible !== (!!search.value && !search.matches(':disabled,[readonly]')))
            fail('清空按钮应随搜索内容显隐');
        }
        if (visible) {
          checked++;
          const r = button.getBoundingClientRect(),
            gap = px(token('selection-inset'));
          if (
            ![
              r.top - box.top,
              box.bottom - r.bottom,
              style.direction === 'rtl' ? r.left - box.left : box.right - r.right
            ].every(v => near(v, gap)) ||
            !near(r.width, r.height) ||
            !concentric(getComputedStyle(button), gap)
          )
            fail('输入框尾钮须为正方形，三边等距，圆角随外框内缩', wanted('U32') ? 'U32' : kind);
        }
      }
      if (track) {
        if (!near(box.width, px(token('switch-width'))) || !near(box.height, px(token('switch-height'))))
          fail('开关轨道尺寸须跟随项目基准');
        if (
          !forced &&
          label &&
          !label.checked &&
          settled(el) &&
          !colorMatches(style.backgroundColor, token('switch-off'))
        )
          fail('开关关闭底色须跟随当前主题的 switch-off');
        const hit = label?.getBoundingClientRect();
        if (!hit || Math.min(hit.width, hit.height) + 0.5 < px(height))
          fail('开关点击区宽高不得小于控件基准高度');
      } else if (!near(parseFloat(style.height), px(height)))
        fail('控件外高应为 ' + height + '，当前为 ' + style.height, 'U32');
      if (!track && !picker && !el.matches('.pds-tabs>button,.pds-content-tabs>.bar>button')) {
        const axis = px(token('radius-control')) * Number(token('corner-factor') || 1);
        if (
          (profiles && style.cornerShape !== token('corner-profile')) ||
          !radius.every(key => near(parseFloat(style['border' + key + 'Radius']), axis))
        )
          fail('控件轮廓与项目圆角不一致', 'U32');
      }
      if (!track && el.dataset.pdsSelection !== 'segment') continue;
      const face = el.querySelector(track ? ':scope>i' : ':scope>[data-indicator]');
      if (!face) {
        fail('缺少滑块或底板');
        continue;
      }
      if (face.hidden) continue;
      if (face.getAnimations().some(a => a.playState === 'running')) {
        pending.push(name);
        continue;
      }
      const inner = getComputedStyle(face),
        rect = face.getBoundingClientRect(),
        gap = rect.top - box.top;
      if (gap <= 0 || !near(gap, box.bottom - rect.bottom)) fail('上下留白不等或底板越界');
      if (track || picker) {
        if (
          !rounded(style, box.height) ||
          !rounded(inner, rect.height) ||
          !near(rect.width, rect.height) ||
          !near(gap, Math.min(rect.left - box.left, box.right - rect.right))
        )
          fail('圆形滑块须与胶囊端部同心');
        if (track) {
          if (!near(gap, px(token('switch-inset')))) fail('开关圆钮内缩须跟随项目基准');
          continue;
        }
      } else {
        if (!concentric(inner, gap)) fail('内外须共用曲线，内半径扣除内缩量', wanted('U32') ? 'U32' : kind);
        if (!wanted('U35')) continue;
        if (
          !forced &&
          (inner.backgroundColor !== 'rgb(255, 255, 255)' ||
            inner.boxShadow.includes('inset') ||
            inner.outlineStyle !== 'none' ||
            ['Top', 'Right', 'Bottom', 'Left'].some(side => parseFloat(inner['border' + side + 'Width']) > 0))
        )
          fail('常规分段使用纯白无描边底板，仅强制配色时增强选中标记');
        const rail = surface(el),
          white = surface(face);
        const layers = [contrast(surface(el.parentElement), rail), contrast(rail, white)];
        if (!forced && layers.some(r => r != null && r < 1.15))
          fail('分段控件的背景、轨道、底板层次太近，邻层明暗比应至少为 1.15');
        if (!forced && layers.includes(null)) pending.push(name + '（复杂底色需目检）');
        for (const option of el.querySelectorAll(':scope>button:not(:disabled,[aria-disabled=true])')) {
          const ratio = contrast(
            luminance(getComputedStyle(option).color),
            option.getAttribute('aria-checked') === 'true' ? white : rail
          );
          if (!forced && ratio != null && ratio < 4.5) {
            fail('分段文字与所在底色的明暗比低于 4.5');
            break;
          }
        }
      }
      const active = el.querySelector(':scope>button[aria-checked=true]');
      if (!active) {
        fail('底板没有对应选项');
        continue;
      }
      const target = active.getBoundingClientRect(),
        selected = getComputedStyle(active);
      if (selected.cornerShape !== inner.cornerShape || selected.borderRadius !== inner.borderRadius)
        fail('选项与底板的圆角不一致');
      if (
        el.scrollWidth <= el.clientWidth &&
        active.matches(':first-of-type,:last-of-type') &&
        !near(gap, Math.min(rect.left - box.left, box.right - rect.right))
      )
        fail('端部留白与上下不等');
      if (
        !near(rect.x, target.x) ||
        !near(rect.width, target.width) ||
        !near(rect.y, target.y) ||
        !near(rect.height, target.height) ||
        !near(gap, px(token('selection-inset'))) ||
        !near(gap, parseFloat(style.paddingLeft)) ||
        !near(gap, parseFloat(style.paddingRight))
      )
        fail('底板与选项或轨道未对齐');
    }
    // Read only the requested cases. Hidden and transitioning controls cannot prove a resting state.
    const visible = el =>
      el?.getClientRects().length && el.checkVisibility?.({ visibilityProperty: true }) !== false;
    const rect = el => el.getBoundingClientRect();
    const labelOf = el => el.id || el.getAttribute('aria-label') || el.closest('[id]')?.id || el.localName;
    function observe(id, selector, test, results = issues) {
      if (!wanted(id)) return;
      for (const el of matches(root, selector)) {
        if (!visible(el) || !el.closest('.pds')) continue;
        const name = labelOf(el);
        if (
          el
            .getAnimations()
            .some(a => a.playState === 'running' && a.effect?.getTiming().iterations !== Infinity)
        ) {
          if (results === issues) pending.push(name);
          continue;
        }
        const reason = test(el, rect(el), getComputedStyle(el));
        checked++;
        if (reason) results.push({ id, control: name, reason });
      }
    }
    observe(
      'U01',
      '[data-overlay-local][data-pds-overlay=sheet][data-open=true] .pds-overlay-surface',
      (el, r) => {
        const v = rect(el.closest('.pds-overlay-viewport'));
        if (
          Math.max(Math.abs(r.left - v.left), Math.abs(r.right - v.right), Math.abs(r.bottom - v.bottom)) >
          1.1
        )
          return '贴边面板与承载区接缝未对齐';
      }
    );
    observe('U02', '[data-pds-anchor][data-open=true] > [data-anchor-panel]', (el, r) => {
      const trigger = el.parentElement.querySelector(':scope>[data-anchor-trigger]');
      if (!visible(trigger)) return '浮层已打开但触发器不可见';
      const t = rect(trigger);
      if (Math.max(t.left - r.right, r.left - t.right, t.top - r.bottom, r.top - t.bottom) > 24)
        return '浮层与触发器脱节';
    });
    observe('U05', '[data-pds-scroll-header] .pds-scroll-heading', (el, r) => {
      const parent = el.closest('[data-pds-scroll-header]');
      if (parent.clientWidth - r.width > 2) return '滚动头部没有铺满内容区';
    });
    observe('U09', '.d-stag.run', el => {
      if (reduced()) return;
      const delays = [...el.children]
        .filter(visible)
        .map(i => parseFloat(getComputedStyle(i).animationDelay));
      if (delays.some((n, i) => i && n <= delays[i - 1])) return '交错入场存在同时起步的相邻项';
    });
    observe('U10', 'svg.pds-checkmark path', (el, r, s) => {
      const frame = el.ownerSVGElement?.querySelector('.pds-check-frame');
      if (!frame || !el.getBBox) return;
      const f = frame.getBBox(),
        p = el.getBBox(),
        stroke = (parseFloat(s.strokeWidth) + parseFloat(getComputedStyle(frame).strokeWidth)) / 2;
      const gaps = [p.x - f.x, p.y - f.y, f.x + f.width - p.x - p.width, f.y + f.height - p.y - p.height].map(
        v => v - stroke
      );
      if (
        Math.max(...gaps) - Math.min(...gaps) > 0.1 ||
        Math.min(...gaps) <= 0 ||
        s.strokeLinecap !== 'round'
      )
        return '勾线描边后的四边留白不一致或缺少圆头';
    });
    observe('U12', '.d-copy button:not(.done) > span', (el, r) => {
      const b = el.parentElement;
      if (visible(b.querySelector('svg')) || b.getAnimations({ subtree: true }).length) return;
      if (Math.abs(r.left + r.right - rect(b).left - rect(b).right) > 2) return '复制文字没有在按钮内居中';
    });
    observe('U14', '[data-pds-refresh][aria-busy=true] .pds-refresh-content', (el, r) => {
      const spinner = el.parentElement.querySelector('.pds-refresh-spinner');
      if (visible(spinner) && rect(spinner).bottom > r.top + 1) return '刷新图标与正文重叠';
    });
    observe('U15', '[data-pds-parallax] .pds-parallax-bg', (el, r) => {
      const box = el.closest('[data-pds-parallax]'),
        v = rect(box);
      if (
        r.top > v.top + box.clientTop + 1 ||
        r.bottom < v.top + box.clientTop + box.clientHeight - 1 ||
        r.width + 1 < box.clientWidth
      )
        return '当前滚动位置的视差背景未覆盖视口';
    });
    observe('U19', '[data-pds-lightbox][data-open=true]', el => {
      const panel = el.querySelector('.pds-overlay-surface'),
        img = el.querySelector('.pds-lightbox-image');
      if (
        !visible(panel) ||
        Math.min(rect(panel).width, rect(panel).height) < 16 ||
        (img?.complete &&
          img.naturalWidth &&
          (!visible(img) || Math.min(rect(img).width, rect(img).height) < 4))
      )
        return '灯箱已打开，面板或已加载图片不可见';
      if (
        el.querySelectorAll('[data-lightbox-index]').length > 1 &&
        (!visible(el.querySelector('[data-lightbox-prev]')) ||
          !visible(el.querySelector('[data-lightbox-next]')))
      )
        return '多图灯箱打开后没有可见的前后翻页入口';
    });
    observe(
      'U29',
      '[data-pds-overlay]:not([data-overlay-local])[data-open=true] > .pds-overlay-viewport > [data-overlay-layer]',
      (layer, r) => {
        const page = layer.ownerDocument.documentElement;
        if (r.left > 1 || r.top > 1 || r.right < page.clientWidth - 1 || r.bottom < page.clientHeight - 1)
          return '全局浮层未覆盖视口，核对祖先裁切或改用局部展示';
      }
    );
    observe(
      'U20',
      '[data-overlay-local][data-pds-overlay=drawer][data-open=true] .pds-overlay-surface',
      (el, r) => {
        const v = rect(el.closest('.pds-overlay-viewport'));
        if (
          Math.max(Math.abs(r.top - v.top), Math.abs(r.right - v.right), Math.abs(r.bottom - v.bottom)) > 1.1
        )
          return '抽屉贴边轮廓与承载区错位';
      }
    );
    observe('U21', '.pds-switch + .pds-switch', (el, r) => {
      const previous = el.previousElementSibling;
      if (!visible(previous)) return;
      const p = rect(previous);
      if (
        Math.min(r.bottom, p.bottom) > Math.max(r.top, p.top) &&
        Math.max(r.left - p.right, p.left - r.right) < 4
      )
        return '同排开关组间距过小';
    });
    observe('U23', '.pds-scramble-glyph[data-scrambling]', el => {
      const base = el.querySelector('.pds-scramble-base'),
        live = el.querySelector('.pds-scramble-live');
      if (
        base &&
        live &&
        /\p{Script=Han}/u.test(base.textContent) &&
        !/\p{Script=Han}/u.test(live.textContent)
      )
        return '中文扰动出现异类字符';
    });
    observe('U24', 'main', (el, r) => {
      if (
        !r.width ||
        !r.height ||
        (!el.innerText.trim() && !el.querySelector('img,video,canvas,iframe,svg,input'))
      )
        return '主内容区没有可见内容';
    });
    observe('U25', '.ref-component + .ref-component', (el, r) => {
      const prev = el.previousElementSibling;
      if (!visible(prev)) return;
      const p = rect(prev);
      if (Math.abs(p.left - r.left) < 2 && r.top - p.bottom > Math.max(120, p.height * 0.75))
        return '相邻材料间存在异常大块空白';
    });
    observe('U25', '[data-pds-photo-grid]', el => {
      if (el.querySelector('img') && !el.querySelector('[data-pds-photo-row]'))
        return '照片网格缺少行标记，无法核对分行和行宽';
    });
    observe('U25', '[data-pds-photo-grid] [data-pds-photo-row]', (el, r) => {
      const frames = [...el.children]
        .map(card => card.querySelector('img')?.parentElement)
        .filter(visible)
        .map(rect);
      if (!frames.length) return;
      const top = frames[0].top,
        height = frames[0].height;
      if (frames.some(f => Math.abs(f.top - top) > 1 || Math.abs(f.height - height) > 1))
        return '同排照片发生二次换行或高度不齐';
      const used = Math.max(...frames.map(f => f.right)) - Math.min(...frames.map(f => f.left));
      if (Math.abs(used - r.width) > 2) return '照片没有对齐预定行宽，检查比例分配与间隙';
    });
    observe('U27', '[role=tablist],.pds-tabs,[data-pds-selection=tabs]', group => {
      if (group.matches('[aria-orientation=vertical],[data-pds-selection=segment]')) return;
      const tabs = [...group.querySelectorAll(':scope > :is(button,[role=tab])')].filter(visible);
      const active = tabs.find(tab => tab.getAttribute('aria-selected') === 'true');
      if (!tabs.length) return;
      const lines = group.querySelectorAll(':scope > [data-indicator]');
      if (lines.length !== 1 || !visible(lines[0])) return '横向标签应共用一条可见的 18 指示线';
      const line = lines[0];
      if (!settled(line)) {
        pending.push(labelOf(group));
        return;
      }
      for (const tab of tabs) {
        if (tab.matches('[data-pds-sweep],.lk') || tab.querySelector('[data-pds-sweep],.lk'))
          return '横向标签不可叠加 47 扫线';
        for (const pseudo of ['::before', '::after']) {
          const bar = getComputedStyle(tab, pseudo);
          if (
            bar.content !== 'none' && bar.position === 'absolute' && parseFloat(bar.height) > 0 &&
            parseFloat(bar.height) <= 3 && parseFloat(bar.width) >= tab.clientWidth / 2 &&
            Math.abs(parseFloat(bar.bottom)) <= 3 && bar.backgroundColor !== 'rgba(0, 0, 0, 0)' &&
            bar.display !== 'none' && bar.visibility !== 'hidden'
          )
            return '标签单独画了下划线，悬停和切换时只保留共用指示线';
        }
      }
      if (!active) return;
      const a = rect(active), b = rect(line), style = getComputedStyle(line);
      if (!b.height || Math.abs(b.left - a.left) > 1.1 || Math.abs(b.right - a.right) > 1.1)
        return '共用指示线未对齐当前项，请按实际位置和宽度落位';
      const times = style.transitionDuration.split(',');
      if (!reduced() && !style.transitionProperty.split(',').some((prop, i) =>
        ['all', 'transform', 'translate'].includes(prop.trim()) && parseFloat(times[i % times.length]) > 0
      ))
        return '指示线缺少平移过渡，请实测 18 的正向与反向切换';
    });
    observe(
      'U28',
      'select:not([multiple]),[aria-haspopup=menu]:has(.pds-select-chevron),' +
        '[data-pds-anchor=dropdown]>button[data-anchor-trigger]:not(:has(svg,img,[role=img]))',
      (el, r, s) => {
        const native = el.localName === 'select';
        if (native && el.size > 1) return;
        const shell = native ? el.parentElement : el;
        const icon = shell.querySelector(':scope > .pds-select-chevron');
        if (!native && !icon && !el.textContent.trim()) return;
        if (native && (!shell.matches('.pds-select-wrap') || s.appearance !== 'none'))
          return '系统下拉箭头不能独立内缩，请用 render select 和 08';
        if (!visible(icon) || getComputedStyle(icon).pointerEvents !== 'none')
          return '下拉缺少独立箭头，或箭头遮挡点击';
        if (!settled(icon)) {
          pending.push(labelOf(el));
          return;
        }
        const host = native ? shell : el.parentElement;
        const open = el.getAttribute('aria-expanded') === 'true';
        if (el.getAttribute('aria-expanded') !== host.dataset.open)
          return '08 下拉的展开状态与触发器不同步，请检查挂载和关闭路径';
        const arrow = getComputedStyle(icon), times = arrow.transitionDuration.split(',');
        if (!reduced() && !arrow.transitionProperty.split(',').some((prop, index) =>
          ['all', 'transform', 'rotate'].includes(prop.trim()) && parseFloat(times[index % times.length]) > 0
        )) return '下拉箭头缺少开合旋转过渡，请复用 08';
        const matrix = new DOMMatrixReadOnly(arrow.transform === 'none' ? undefined : arrow.transform);
        const angle = Math.atan2(matrix.b, matrix.a) + (parseFloat(arrow.rotate) || 0) * Math.PI / 180;
        if (Math.cos(angle) * (open ? -1 : 1) < 0.999)
          return open ? '08 展开后箭头应转向上方' : '08 收起后箭头应回到朝下状态';
        const i = rect(icon),
          end = s.direction === 'rtl' ? i.left - r.left : r.right - i.right,
          pad = px(s.getPropertyValue('--pds-field-pad-x').trim()) || parseFloat(s.paddingInlineStart);
        if (
          !i.width || !i.height || Math.abs(i.top + i.bottom - (r.top + r.bottom)) > 2 ||
          !pad || (native || arrow.position === 'absolute'
            ? Math.abs(end - pad) > 1.1 || parseFloat(s.paddingInlineEnd) < i.width + 2 * pad - 1
            : end < pad - 1)
        )
          return '下拉箭头未按字段内缩居中，或文字占用了箭头空间';
        if (native) {
          const menu = shell.querySelector(':scope > [data-anchor-panel][role=listbox]');
          if (!menu || !shell.matches('[data-pds-anchor=dropdown]') || el.getAttribute('aria-controls') !== menu.id)
            return '单选只有收起样式，未挂载 08 下拉菜单';
          const panel = getComputedStyle(menu);
          if (!['fixed', 'absolute'].includes(panel.position) ||
              (!reduced() && !panel.transitionDuration.split(',').some(t => parseFloat(t) > 0)))
            return '08 缺少定位或展开过渡，请核对菜单样式';
          if (el.getAttribute('aria-expanded') === 'true' && !visible(menu))
            return '单选已展开，但列表不可见';
        }
        if (forced || !el.closest('tr,[role=row]') || el.disabled) return;
        const backdrop = surface(shell.parentElement), ratio = contrast(surface(el), backdrop);
        if (ratio == null || ratio > 1.02) return;
        const outlined = style => style.boxShadow !== 'none' || style.outlineStyle !== 'none' ||
          ['Top', 'Bottom', 'Left', 'Right'].every(side =>
            parseFloat(style['border' + side + 'Width']) > 0 &&
            contrast(luminance(style['border' + side + 'Color']), backdrop) > 1.02
          );
        if (!outlined(s) && !(native && outlined(getComputedStyle(shell))))
          return '下拉框与表格行融为同一底色，请核对常态和整行悬停时的边界';
      }
    );
    observe('U30', '.size-list h3 > [data-pds-token-value]', (el, r) => {
      const label = el.parentElement;
      if (r.right > rect(label).right + 1 || label.scrollWidth > label.clientWidth + 1)
        return '尺寸名称、数值或单位显示不全，请减少列数';
    });
    const typeTitle = ':is([data-type-token=display],[data-type-token=display-small],[data-type-token=heading],[data-type-token=subheading]) .pds-reference-type-text';
    observe('U30', 'h1,h2,h3,h4,h5,h6,[role=heading],.pds-title,' + typeTitle, (el, r, s) => {
      if (!el.textContent.trim()) return;
      const h =
        r.height -
        ['paddingTop', 'paddingBottom', 'borderTopWidth', 'borderBottomWidth'].reduce(
          (n, k) => n + parseFloat(s[k]),
          0
        );
      const line = parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.25;
      if (h < 1.5 * line && !el.querySelector('br')) return;
      const range = document.createRange();
      range.selectNodeContents(el);
      const rows = [...range.getClientRects()].filter(
        box => box.width && box.height && box.height < 1.5 * line
      );
      if (el.querySelector('br') || rows.some(box => Math.abs(box.top - rows[0].top) > 0.65 * line))
        return '标题实际换行，请保持单行并复核溢出';
    });
    observe(
      'U31',
      '.d-link .lk,a[rel~=next],a[rel~=prev],[data-pds-sweep],.pds-button--quiet',
      (el, r, s) => {
        const quiet = el.matches('.pds-button--quiet');
        if (
          quiet &&
          (!el.textContent.trim() ||
            el.matches(
              '[aria-pressed],[data-pds-option],[data-feedback-run],[data-pds-copy],:disabled,[aria-disabled=true]'
            ))
        )
          return;
        if (s.textDecorationLine.includes('underline')) return '文字操作叠加了原生下划线';
        if (!el.matches('.lk,[data-pds-sweep]') && el.querySelector('.lk,[data-pds-sweep]')) return;
        const line = getComputedStyle(el, '::after');
        if (
          line.content === 'none' ||
          line.display === 'none' ||
          line.visibility === 'hidden' ||
          !parseFloat(line.height) ||
          parseFloat(line.width) < 1
        )
          return '文字操作缺少 47 扫线，图文混排时只标记文字';
        const trigger = el.closest('button,a,[role=button]');
        if (
          trigger?.matches(
            ':is(:hover,:focus-visible):not(:disabled,[aria-disabled=true],[aria-busy=true])'
          ) &&
          (!Number(line.opacity) ||
            (line.transform !== 'none' && new DOMMatrixReadOnly(line.transform).a < 0.98))
        )
          return '悬停或聚焦后 47 扫线未展开';
        if (!reduced() && !line.transitionDuration.split(',').some(t => parseFloat(t) > 0))
          return '扫线缺少过渡，请核对悬停和键盘聚焦';
      }
    );
    observe('U36', '[data-step-next],[data-step-previous]', (el, r) => {
      const face = el.closest('[data-pds-feedback=stepper]')?.querySelector('.pds-feedback');
      if (face && visible(face) && r.top < rect(face).bottom - 1) return '步骤操作与步骤展示区发生重叠';
    });
    observe('U39', '[data-pds-sidebar]', (el, r, s) => {
      const edge = el.querySelector(':scope>.pds-splitter');
      if (!visible(edge) || getComputedStyle(edge).pointerEvents === 'none')
        return '常驻侧栏没有可操作的拖动边界';
      if (edge.textContent.trim()) return '侧栏边界存在可见拖动提示';
      const target = Math.min(
        px(s.getPropertyValue('--pds-rail').trim() || '20vw'),
        px(s.getPropertyValue('--pds-rail-cap').trim() || '320px')
      );
      const initial = Math.max(parseFloat(s.minWidth), Math.min(parseFloat(s.maxWidth), target));
      if (!s.getPropertyValue('--pds-rail-choice').trim() && Math.abs(r.width - initial) > 1)
        return '默认侧栏应按视口宽度的 20% 取值并受 rail-cap 封顶，且遵守可拖动范围';
    });
    observe('U40', '.pds-button:not(.pds-button--quiet,:disabled,[aria-disabled=true])', (el, r, s) => {
      if (forced) return;
      if (
        parseFloat(s.borderTopWidth) > 0 &&
        s.borderTopStyle !== 'none' &&
        !/rgba\(.+,\s*0\)$/.test(s.borderTopColor)
      )
        return '按钮有可见描边，请核对主次样式';
      if (el.matches(':active:is(:hover,:focus-visible):not([aria-busy=true])')) {
        const face = getComputedStyle(el, '::before');
        if (
          !s.boxShadow.includes('inset') &&
          !(face.content !== 'none' && Number(face.opacity) > 0 && face.boxShadow.includes('inset'))
        )
          return '按住时没有内凹阴影';
      }
    });
    observe('U41', 'img[class*=cover],img[class*=hero],img[fetchpriority=high]', (el, r, s) => {
      if (el.complete && !el.naturalWidth) return '主图加载失败';
      if (/grayscale\(1\)/.test(s.filter)) return '主图被强制去色';
    });
    observe('U43', 'button,.pds-button,[role=button]', (el, r) => {
      if (!el.textContent.trim() || el.closest('[data-pds-title-list]')) return;
      const range = document.createRange();
      for (const node of el.childNodes) {
        if (node.nodeType === Node.TEXT_NODE) {
          if (!node.textContent.trim()) continue;
        } else if (
          node.nodeType !== Node.ELEMENT_NODE ||
          !visible(node) ||
          ['absolute', 'fixed'].includes(getComputedStyle(node).position)
        )
          continue;
        // Floating badges are outside the label. Measure in-flow text and icons only.
        range.selectNode(node);
        for (const box of range.getClientRects()) {
          if (box.width && (box.left < r.left - 1 || box.right > r.right + 1))
            return '按钮图文超出点击区，请按内容留宽并检查相邻标题';
        }
      }
    });
    observe('U44', '[data-pds-toast][data-open=true] [data-toast-surface]', (el, r, s) => {
      const toast = el.closest('[data-pds-toast]');
      const duration = get(toast, 'toast')?.getDuration?.() ?? Number(toast.dataset.duration);
      if (!duration || reduced()) return;
      const bar = el.querySelector('.pds-toast-progress');
      if (!visible(bar) || !bar.offsetWidth || bar.offsetHeight < 2) return '限时提示未显示底部倒计时线';
      const style = getComputedStyle(bar);
      const ratio = contrast(luminance(style.backgroundColor), luminance(s.backgroundColor));
      if (
        Number(style.opacity) === 0 ||
        style.backgroundColor === 'rgba(0, 0, 0, 0)' ||
        (!forced && ratio != null && ratio < 3)
      )
        return '倒计时线与提示底色难以分辨，请在两套主题下复查';
      if (!bar.getAnimations().some(a => a.playState === 'running' || a.playState === 'finished'))
        return '倒计时线未随提示剩余时间变化';
    });
    observe('U47', '.pds-table td.number', (el, r) => {
      if (el.childElementCount || !/^\S+$/.test(el.textContent.trim())) return;
      const range = document.createRange();
      range.selectNodeContents(el);
      const lines = [...range.getClientRects()].filter(box => box.width);
      if (lines.some(box => box.top > lines[0].top + 2 || box.right > r.right + 1))
        return '表格编号断行或越界，请保留完整的单行编号';
    });
    // 下面的比例只筛出值得复看的画面，不参与排版，也不计入 issues。
    const modal = ['U49','U50','U51'].some(wanted) && document.querySelector('dialog[open]:modal');
    const advise = (id, selector, test) => observe(id, selector, (el, r, s) => {
      if ((modal && !modal.contains(el)) || el.closest('[inert],[hidden],[aria-hidden=true],[aria-busy=true],.pds-demo') ||
          r.right <= 0 || r.left >= innerWidth || r.bottom <= 0 || r.top >= innerHeight ||
          !Number(s.opacity) || el.checkVisibility?.({opacityProperty:true}) === false) return;
      return test(el, r, s, selector);
    }, warnings);
    const media = 'img,video,canvas,svg,[role=img],iframe';
    // Merge vertical ranges of rendered text, controls and media. A stretched wrapper is not content.
    function coverage(el, top, height) {
      const bands = [], range = document.createRange();
      const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      for (let node; (node = walker.nextNode()); ) {
        if (!node.data.trim() || !visible(node.parentElement) || node.parentElement.closest('script,style')) continue;
        range.selectNodeContents(node);
        for (const box of range.getClientRects()) if (box.width) bands.push(box);
      }
      for (const child of el.querySelectorAll(media + ',input,select,textarea,button,[role=button]')) {
        if (visible(child) && child.checkVisibility?.({ opacityProperty: true }) !== false) bands.push(rect(child));
      }
      let end = top, space = 0, gap = 0;
      for (const b of bands.sort((a,b) => a.top - b.top)) {
        if (b.bottom <= end || b.top >= top + height) continue;
        gap = Math.max(gap, b.top - end);
        space += Math.max(0, b.top - end);
        end = Math.min(top + height, b.bottom);
      }
      const tail = top + height - end;
      return { filled: 1 - (space + tail) / height, gap: Math.max(gap, tail) / height };
    }
    const controlsHeight = s => px(s.getPropertyValue('--pds-button-height').trim() || '42px');
    const textSize = s => px(s.getPropertyValue('--pds-control-font').trim() || '14px');
    const percent = n => Math.round(100 * n) + '%';
    advise('U49', 'aside,[role=complementary],.right-panel,.detail-panel,.right-sidebar,.right-pane,.detail-pane,.inspector', (el, r, s) => {
      if (!el.parentElement || el.closest('dialog,[role=dialog],[data-pds-sidebar],nav,[popover],[role=navigation]') ||
          /absolute|fixed/.test(s.position) || /url\(|image-set\(/.test(s.backgroundImage) ||
          el.querySelector('[aria-busy=true],[role=progressbar]')) return;
      const peer = [...el.parentElement.children].filter(n => n !== el && visible(n)).map(rect)
        .filter(b => b.right <= r.left + 1 && b.top < r.bottom && b.bottom > r.top)
        .sort((a,b) => b.width - a.width)[0];
      if (!peer || peer.width < r.width || r.width < peer.width * .2) return;
      const top = Math.max(0, r.top, peer.top);
      const height = Math.min(innerHeight, peer.bottom) - top;
      if (height < controlsHeight(s) * 10) return;
      // Independent, naturally sized blocks beside a long page leave useful whitespace.
      if (s.backgroundColor === 'rgba(0, 0, 0, 0)' && !parseFloat(s.borderLeftWidth) &&
          [...el.children].filter(n => visible(n) && (parseFloat(getComputedStyle(n).borderTopWidth) ||
            getComputedStyle(n).backgroundColor !== 'rgba(0, 0, 0, 0)')).length >= 2) return;
      const used = coverage(el, top, height);
      // A single unused band can outweigh all the content even in an otherwise dense panel.
      if (used.gap > .3 && (used.filled < .4 || used.gap > used.filled))
        return '右栏占相邻两区宽度的 ' + percent(r.width / (r.width + peer.width)) + '，连续留空约 ' +
          percent(used.gap) + '。核对少量与满载时是否需要常驻对照，可考虑分块或按需展开。';
    });
    advise('U50', 'tbody,ul,ol,[role=list],[role=grid],.list,.grid,.results,.cards,[class$="-list"],[class$="-grid"]', (el, r, s) => {
      if (el.closest('nav,aside,[data-pds-sidebar],[data-pds-photo-grid],.pds-reading,[role=menu],[role=navigation]')) return;
      const rows = [];
      for (const n of el.children) {
        if (!n.matches('li,tr,article,[role=row],[role=listitem],a,button,.card,.row,[class$="-card"],[class$="-row"]') ||
            !visible(n) || n.closest('[aria-hidden=true],[aria-busy=true]')) continue;
        const box = rect(n);
        if (box.bottom > 0 && box.top < innerHeight) rows.push(n);
        if (rows.length === 6) break;
      }
      if (rows.length < 3) return;
      let sparse = 0, tiny = 0;
      for (const row of rows) {
        const box = rect(row), style = getComputedStyle(row);
        const key = row.querySelector('h2,h3,h4,[role=heading],.pds-title,.title,[scope=row],strong') || row;
        if (!key.textContent.trim() || !visible(key) || style.backgroundImage !== 'none') continue;
        if (parseFloat(getComputedStyle(key).fontSize) < textSize(s) * .9) tiny++;
        if (box.height >= controlsHeight(s) * 3 && !row.querySelector('img,video,canvas,figure,iframe') &&
            coverage(row, box.top, box.height).filled < .27) sparse++;
      }
      if (tiny >= rows.length * 2 / 3) return '多条记录的主要文字小于常规控件文字，请核对相近记录能否直接辨认。';
      if (sparse >= rows.length * 2 / 3) return '多条记录占用较大，文字和操作集中在少数几行。核对关键差异能否直接扫读。';
    });
    advise('U50', 'dialog[open],[role=dialog],.detail-panel', (el, r, s) => {
      const fields = [...el.querySelectorAll('dd,td,[data-field],.detail-specs')].filter(visible);
      if (fields.length < 3 || r.width * r.height >= innerWidth * innerHeight * .18) return;
      const small = fields.filter(n => parseFloat(getComputedStyle(n).fontSize) < textSize(s));
      if (small.length > fields.length / 2)
        return '详情占视口约 ' + percent(r.width * r.height / (innerWidth * innerHeight)) +
          '，过半字段小于控件正文。核对关键内容是否比列表更易辨认，次要注释可保留。';
    });
    advise('U50', '[role=toolbar],.filter-bar,.filters,[role=search]', (el, r, s) => {
      const groups = [...el.children].filter(n => visible(n) && n.querySelectorAll('button,[role=tab],[role=radio]').length >= 2);
      for (let i = 1; i < groups.length; i++) {
        const a = rect(groups[i-1]), b = rect(groups[i]), gap = b.top - a.bottom;
        if (gap >= 0 && gap < controlsHeight(s) * .15 && Math.min(a.right,b.right) > Math.max(a.left,b.left))
          return '上下两组筛选只隔 ' + Math.round(gap) + 'px，核对组间层级与常用操作。';
      }
    });
    advise('U51', '[aria-current=true],[aria-current=page],[aria-selected=true],[aria-pressed=true],[data-active=true],.is-active,.is-current,.is-selected,.selected,.active,.current', (el, r, s, current) => {
      if (forced || !el.closest('nav,aside,[data-pds-sidebar],[data-pds-title-list],[role=navigation],[role=listbox]') ||
          el.closest('table,[role=tablist],[data-pds-selection],[aria-multiselectable=true]') ||
          el.matches(':focus-visible,[aria-invalid=true],[role=tab],[role=checkbox]') ||
          el.querySelector('input[type=checkbox],[role=checkbox]') || s.backgroundImage !== 'none') return;
      // Also handle list navigation where each link is wrapped in its own li.
      const wrapper = el.parentElement;
      if (!wrapper) return;
      const peers = wrapper.matches('li') && wrapper.childElementCount === 1 && wrapper.parentElement ?
        [...wrapper.parentElement.children].map(n => n.firstElementChild) : [...wrapper.children];
      const peer = peers.find(n => {
        if (n?.localName !== el.localName || n.matches(current + ',:hover') || !visible(n)) return false;
        const b = rect(n);
        return (b.bottom <= r.top + 1 || b.top >= r.bottom - 1) &&
          Math.min(b.right,r.right) - Math.max(b.left,r.left) > Math.min(b.width,r.width) / 2;
      });
      if (!peer || (contrast(surface(el), surface(peer)) || 1) < 1.05) return;
      const stripe = node => {
        const style = getComputedStyle(node);
        if (['Left','Right'].some(side => parseFloat(style['border'+side+'Width']) >= 2 &&
            parseFloat(style['border'+side+'Width']) > parseFloat(style.borderTopWidth) &&
            style['border'+side+'Color'] !== 'rgba(0, 0, 0, 0)')) return true;
        if (/(?:^|\s)-?[2-5]px 0px 0px 0px inset\b/.test(style.boxShadow)) return true;
        return ['::before','::after'].some(part => {
          const mark = getComputedStyle(node, part);
          return mark.content === '""' && mark.position === 'absolute' && mark.display !== 'none' &&
            mark.visibility === 'visible' && Number(mark.opacity) > .5 &&
            mark.backgroundColor !== 'rgba(0, 0, 0, 0)' && parseFloat(mark.width) > 0 &&
            parseFloat(mark.width) <= 5 && parseFloat(mark.height) >= 10 &&
            (Math.abs(parseFloat(mark.left)) <= 5 || Math.abs(parseFloat(mark.right)) <= 5);
        });
      };
      if (stripe(el) && !stripe(peer)) return '当前项相比相邻项同时增加底色和竖条。若表达同一状态，可去掉竖条，保留焦点和独立业务标记。';
    });
    return { checked, continuousCorners: profiles, pending, issues, warnings };
  }
  /* check-geometry:end */
  window.PersonalDesign = {
    version: release,
    release,
    mount,
    destroy,
    register,
    create,
    get,
    uniqueId,
    reduced,
    copy,
    replay,
    setVisible,
    checkGeometry
  };
})();
