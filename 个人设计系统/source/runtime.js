/* Framework-free foundation. Explicit lifecycle; one controller per object. */
const PersonalDesign = (() => {
  const release = '__PDS_RELEASE__';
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
  const projectSelector = '.pds[data-pds-project]';
  // A component may override its project's wording. Never insert translations as HTML.
  function message(element, key, fallback, values = {}) {
    const attr = 'data-pds-msg-' + key;
    const text = element.getAttribute(attr) || element.closest(projectSelector)?.getAttribute(attr) || fallback;
    return text.replace(/\{(\w+)\}/g, (token, name) => Object.hasOwn(values, name) ? values[name] : token);
  }
  // Share focus tracking even when only a child view is mounted.
  const roots = new WeakMap();
  function trackInput(element, ctx) {
    const root = element.closest(projectSelector);
    if (!root) return;
    let owner = roots.get(root);
    if (!owner) {
      const events = scope(), initial = root.getAttribute('data-pds-focus');
      const owns = e => e.target.closest?.(projectSelector) === root;
      events.on(root, 'pointerdown', e => {
        if (owns(e)) root.dataset.pdsFocus = 'pointer';
      }, true);
      events.on(root, 'keydown', e => {
        if (!owns(e) || e.isComposing || modifiers.has(e.key)) return;
        if (e.key === 'Escape') {
          if (root.dataset.pdsFocus === 'pointer') root.dataset.pdsFocus = 'quiet';
        } else if (root.dataset.pdsFocus !== 'keyboard') root.dataset.pdsFocus = 'keyboard';
      }, true);
      events.cleanup(() => {
        if (initial === null) root.removeAttribute('data-pds-focus');
        else root.dataset.pdsFocus = initial;
      });
      owner = { events, users: 0 };
      roots.set(root, owner);
    }
    owner.users++;
    ctx.cleanup(() => {
      if (--owner.users) return;
      roots.delete(root);
      owner.events.destroy();
    });
  }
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
  // No promise means no handler accepted the action, or the handler already cancelled it.
  function requestAction(root, options, action, signal, fields = {}) {
    let response;
    if (options.onAction) response = options.onAction(action, { root, ...fields, signal });
    else {
      let handled = false;
      const detail = {
        action, ...fields, signal,
        respondWith(value) {
          if (handled) throw new Error('同一动作只能响应一次');
          handled = true;
          response = value;
        }
      };
      root.dispatchEvent(new CustomEvent('pds:action', { bubbles: true, cancelable: true, detail }));
      if (!handled) return;
    }
    if (signal.aborted) {
      // A synchronous exit can precede the abort listener. Still consume a late rejection.
      Promise.resolve(response).catch(() => {});
      return;
    }
    return Promise.race([
      response,
      new Promise(resolve => signal.addEventListener('abort', () => resolve(false), { once: true }))
    ]);
  }
  // Finish in reverse order, preserving the first error even if a later cleanup throws.
  function unwind(tasks, start = 0, failure) {
    while (tasks.length > start) {
      const cleanup = tasks.pop();
      try {
        cleanup();
      } catch (error) {
        failure ??= { error };
      }
    }
    if (failure) throw failure.error;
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
      requestAction,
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
        unwind(cleanups);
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
  // Nested create/mount calls share the undo stack, but each can fail independently.
  let pending;
  function initialize(build) {
    const parent = pending, tasks = parent ?? [], start = tasks.length;
    pending = tasks;
    try {
      return build();
    } catch (error) {
      // A synchronous remount during cleanup starts its own stack.
      pending = undefined;
      unwind(tasks, start, { error });
    } finally {
      pending = parent;
    }
  }
  function create(id, element, options = {}) {
    const def = definitions.get(id);
    if (!def) throw new Error('未知材料：' + id);
    const existing = get(element, id);
    if (existing) return existing;
    return initialize(() => {
      const ctx = scope(), map = nodes.get(element) || new Map();
      nodes.set(element, map);
      const record = { element, id, handle: null };
      const destroy = () => {
        if (map.get(id) === record) map.delete(id);
        live.delete(record);
        ctx.destroy();
      };
      try {
        trackInput(element, ctx);
        record.handle = { ...def.factory(element, ctx, options), destroy };
      } finally {
        pending.push(destroy);
      }
      map.set(id, record);
      live.add(record);
      return record.handle;
    });
  }
  function mount(root = document, accepts = () => true) {
    return initialize(() => {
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
    });
  }
  function destroy(root = document, accepts = () => true) {
    const tasks = [];
    for (const { element, handle } of live) {
      if ((element === root || root.contains(element)) && accepts(element)) tasks.push(handle.destroy);
    }
    unwind(tasks);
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
      // Apply a native search edit so controlled inputs can observe the value transition.
      input.setRangeText('', 0, input.value.length, 'start');
      input.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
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
    group.setAttribute('aria-label', message(slot, 'theme', group.getAttribute('aria-label') || '配色主题'));
    group.querySelectorAll('button').forEach(button => {
      const label = message(slot, 'theme-' + button.dataset.value, button.textContent);
      if (label !== button.textContent) button.textContent = label;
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
    // The old neutral palette was light. A migrated project keeps those colors in clay.
    // Reading a shared preference must not rewrite a 2.x page's stored choice.
    const storedTheme = value => value === 'neutral' ? 'clay' : value;
    function restore() {
      try {
        const saved = localStorage.getItem(key);
        if (saved !== null) {
          if (apply(storedTheme(saved))) return;
          localStorage.removeItem(key);
        }
      } catch {
        /* Storage is optional. */
      }
      if (!apply(storedTheme(root.dataset.pdsTheme))) apply(initial);
    }
    ctx.on(group, 'pds:select', e => apply(e.detail.value, true));
    ctx.on(root, 'pds:theme', e => {
      if (control.getValue() !== e.detail.value) control.select(e.detail.value, false, false);
    });
    ctx.on(window, 'pageshow', e => {
      if (e.persisted) restore();
    });
    ctx.on(window, 'storage', e => {
      if (e.key === key && !apply(storedTheme(e.newValue))) apply(initial);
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
    return { getValue: control.getValue, setTheme: (name, save = true) => apply(name, save) };
  });
  /* theme-picker:end */
  /* sidebar:start */
  register('sidebar', '[data-pds-sidebar]', (side, ctx, { drawer } = {}) => {
    const right = !!drawer || side.dataset.pdsSide === 'right';
    // The reading column uses the left rail width. Right panels keep their choice local.
    const owner = right ? side : side.parentElement;
    const project = side.closest('[data-pds-project]')?.dataset.pdsProject;
    const name = drawer?.id || side.dataset.pdsSidebar || side.id || 'left';
    const key = 'pds:sidebar:' + (project || location.pathname) + ':' +
      (drawer ? 'drawer:' : right ? 'right:' : '') + name;
    const property = right ? '--pds-panel-choice' : '--pds-rail-choice';
    const original = owner.style.getPropertyValue(property);
    const direction = right ? -1 : 1;
    const columns = side.parentElement.matches('.pds-columns');
    const basis = () => drawer || columns ? side.parentElement.clientWidth : innerWidth;
    const edge = document.createElement('div');
    edge.className = 'pds-splitter';
    edge.tabIndex = 0;
    edge.setAttribute('role', 'separator');
    edge.setAttribute('aria-orientation', 'vertical');
    edge.setAttribute('aria-controls', uniqueId(side, 'pds-side'));
    edge.setAttribute('aria-label', side.getAttribute('aria-label') || (drawer && side.querySelector('h3')?.textContent) || message(side, 'sidebar', '侧栏'));
    if (right) edge.dataset.edge = 'left';
    side.append(edge);
    let drag = null,
      ratio = null;
    const width = () => side.getBoundingClientRect().width;
    function bounds() {
      const style = getComputedStyle(side);
      const pixels = value => value.endsWith('%') ? parseFloat(value) * basis() / 100 : parseFloat(value);
      const lo = pixels(style.minWidth) || 0;
      return [lo, Math.max(lo, pixels(style.maxWidth) || basis())];
    }
    function describe() {
      if (!width()) return;
      const [lo, hi] = bounds(),
        now = Math.round(width());
      edge.setAttribute('aria-valuemin', Math.round(lo));
      edge.setAttribute('aria-valuemax', Math.round(hi));
      edge.setAttribute('aria-valuenow', now);
      edge.setAttribute('aria-valuetext', message(side, 'width', '{width} 像素', { width: now }));
    }
    function apply(value) {
      if (ratio === value) return;
      side.dispatchEvent(new Event('pds:beforeresize'));
      ratio = value;
      owner.style.setProperty(property, value === null ? original : value + (drawer ? '%' : columns ? 'cqw' : 'vw'));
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
      if (Number.isFinite(px) && basis()) apply((px * 100) / basis());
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
      if (drag?.id === e.pointerId) move(drag.start + direction * (e.clientX - drag.x));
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
      const step = direction * (e.shiftKey ? 32 : 8);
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
    if (drawer || columns) ctx.observe(new ResizeObserver(describe), side.parentElement);
    ctx.cleanup(() => {
      finish(false);
      owner.style.setProperty(property, original);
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
      if (list.closest(projectSelector)?.dataset.pdsFocus === 'keyboard' && e.target.matches(selector)) {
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
        const success = await copy(text);
        if (ctx.alive && current === request) {
          status.textContent = success
            ? message(button, 'clipboard', '已复制到剪贴板')
            : message(button, 'copy-error', '未能复制，请重试。');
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
  return {
    version: release,
    release,
    mount,
    destroy,
    register,
    create,
    get,
    uniqueId,
    message,
    reduced,
    copy,
    replay,
    setVisible
  };
})();
