/* Framework-free foundation. Explicit lifecycle; one controller per object. */
(() => {
  const release = '__PDS_RELEASE__';
  document.documentElement.dataset.pdsRelease = release;
  // Escape alone never switches a pointer interaction into keyboard focus styling.
  document.documentElement.dataset.pdsFocus='quiet';
  document.addEventListener('pointerdown',()=>{document.documentElement.dataset.pdsFocus='quiet';},true);
  document.addEventListener('keydown',e=>{
    if(['Tab','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End','PageUp','PageDown','Enter',' ','ContextMenu'].includes(e.key)||(e.shiftKey&&e.key==='F10')||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'))document.documentElement.dataset.pdsFocus='keyboard';
  },true);
  const definitions = new Map(), nodes = new WeakMap(), live = new Set();
  let serial = 0;
  const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.motion === 'reduced';
  const matches = (root, selector) => [...(root.matches?.(selector) ? [root] : []), ...root.querySelectorAll(selector)];
  const uid = prefix => prefix + '-' + (++serial);
  function uniqueId(element, prefix) {
    const id = element.id;
    if (!id || [...element.ownerDocument.querySelectorAll('[id]')].some(el => el !== element && el.id === id)) {
      let next;
      do { next=uid(prefix); } while ([...element.ownerDocument.querySelectorAll('[id]')].some(el=>el!==element&&el.id===next));
      element.id=next;
    }
    return element.id;
  }
  function scope() {
    let alive = true;
    const cleanups = [], timers = new Set(), frames = new Set();
    return {
      get alive() { return alive; },
      on(target, type, listener, options) { target.addEventListener(type, listener, options); cleanups.push(() => target.removeEventListener(type, listener, options)); },
      observe(observer, target, options) { observer.observe(target, options); cleanups.push(() => observer.disconnect()); return observer; },
      cleanup(fn) { cleanups.push(fn); },
      animate(target, frames, options) { const animation = target.animate(frames, options); cleanups.push(() => animation.cancel()); return animation; },
      timeout(fn, ms) { const id = setTimeout(() => { timers.delete(id); if (alive) fn(); }, ms); timers.add(id); return id; },
      cancelTimer(id) { clearTimeout(id); timers.delete(id); },
      frame(fn) { const id = requestAnimationFrame(t => { frames.delete(id); if (alive) fn(t); }); frames.add(id); return id; },
      cancelFrame(id) { cancelAnimationFrame(id); frames.delete(id); },
      destroy() { if (!alive) return; alive = false; timers.forEach(clearTimeout); frames.forEach(cancelAnimationFrame); cleanups.reverse().forEach(fn => fn()); }
    };
  }
  function register(id, selector, factory) {
    if (definitions.has(id)) throw new Error('材料已注册：' + id);
    definitions.set(id, {selector, factory});
  }
  function get(element, id) { return nodes.get(element)?.get(id)?.handle; }
  function create(id, element, options = {}) {
    const def = definitions.get(id);
    if (!def) throw new Error('未知材料：' + id);
    const existing = get(element, id);
    if (existing) return existing;
    const ctx = scope(), map = nodes.get(element) || new Map();
    nodes.set(element, map);
    const record = {element, id, handle: null};
    const destroy = () => { ctx.destroy(); map.delete(id); live.delete(record); };
    try { record.handle = {...def.factory(element, ctx, options), destroy}; }
    catch (error) { destroy(); throw error; }
    map.set(id, record); live.add(record);
    return record.handle;
  }
  function mount(root = document) {
    matches(root, "[data-pds-accordion],[data-pds-tabs]").forEach(el=>{if(el.id)uniqueId(el,"pds-group");});
    definitions.forEach((def, id) => matches(root, def.selector).forEach(el => create(id, el)));
    return root;
  }
  function destroy(root = document) {
    [...live].filter(r => r.element === root || root.contains(r.element)).reverse().forEach(r => r.handle.destroy());
  }
  /* context-visibility:start */
  function setVisible(element, visible, {focus} = {}) {
    if (!element) return;
    if (!visible && element.contains(document.activeElement)) focus?.focus({preventScroll: true});
    element.hidden = !visible;
  }
  /* context-visibility:end */
  register('disclosure', 'details.pds-disclosure,[data-pds-disclosure]', (element, ctx) => {
    const native = element.tagName === 'DETAILS';
    if (element.id) uniqueId(element, 'pds-disclosure');
    const trigger = native ? element.querySelector(':scope > summary') : element.querySelector('[data-disclosure-trigger]');
    const body = native ? element.querySelector(':scope > .pds-reveal-body') : element.querySelector('.pds-reveal-body');
    if (!trigger || !body) throw new Error('展开材料缺少入口或内容');
    const bodyId = uniqueId(body, 'pds-reveal');
    trigger.setAttribute('aria-controls', bodyId);
    let desired = native ? element.open : element.classList.contains('open'), retainingOpen = false, timer;
    const finish = () => { if (!desired) { retainingOpen = false; if (native) element.open = false; } };
    function setOpen(open, immediate = false) {
      if (!ctx.alive) return false;
      const changed = desired !== Boolean(open);
      ctx.cancelTimer(timer); desired = Boolean(open); retainingOpen = false;
      if (desired) {
        const group = element.closest('[data-pds-accordion="single"]');
        if (group) matches(group, '[data-pds-disclosure],details.pds-disclosure').filter(other => other !== element && other.closest('[data-pds-accordion="single"]') === group).forEach(other => get(other, 'disclosure')?.setOpen(false));
      }
      if (!desired && body.contains(document.activeElement)) trigger.focus({preventScroll: true});
      body.inert = !desired; body.setAttribute('aria-hidden', String(!desired)); trigger.setAttribute('aria-expanded', String(desired));
      if (native && desired && !element.open) { element.open = true; void body.offsetHeight; }
      if (!native) element.classList.toggle('open', desired);
      body.dataset.expanded = String(desired);
      if (changed) element.dispatchEvent(new CustomEvent('pds:disclosure', {bubbles:true,detail:{open:desired}}));
      if (!desired && native) {
        if (immediate || reduced()) { finish(); return; }
        retainingOpen = element.open;
        const durations = getComputedStyle(body).transitionDuration.split(',').map(t => parseFloat(t) * (t.trim().endsWith('ms') ? 1 : 1000));
        const duration = Math.max(0, ...durations);
        if (!duration) finish(); else timer = ctx.timeout(finish, duration + 50);
      }
    }
    body.dataset.expanded = String(desired); body.inert = !desired; body.setAttribute('aria-hidden', String(!desired));
    trigger.setAttribute('aria-expanded', String(desired));
    if (native) element.dataset.disclosureReady = 'true';
    ctx.on(trigger, 'click', e => { e.preventDefault(); setOpen(!desired); });
    ctx.on(element, 'keydown', e => { if (e.key === 'Escape' && desired) { e.preventDefault(); e.stopPropagation(); setOpen(false); } });
    ctx.on(body, 'transitionend', e => { if (e.target === body && e.propertyName === 'grid-template-rows') finish(); });
    if (native) ctx.on(element, 'toggle', () => { if (!retainingOpen && element.open !== desired) setOpen(element.open, true); });
    ctx.cleanup(() => { if (native) { element.open = desired; delete element.dataset.disclosureReady; } });
    return {setOpen, toggle: () => setOpen(!desired), getOpen: () => desired};
  });
  register('selection', '[data-pds-selection]', (group, ctx) => {
    const navigation = group.dataset.pdsSelection === 'navigation';
    const buttons = [...group.querySelectorAll(navigation ? ':scope > a' : ':scope > button')], indicator = group.querySelector('[data-indicator]');
    if (!buttons.length || !indicator) throw new Error('选择材料缺少选项或指示条');
    const segmented = group.dataset.pdsSelection === 'segment', attr = navigation ? 'aria-current' : segmented ? 'aria-checked' : 'aria-selected';
    const isCurrent = button => navigation ? button.hasAttribute(attr) : button.getAttribute(attr) === 'true';
    const field = group.querySelector(':scope > [data-selection-value]');
    const initial = field?.dataset.defaultValue ?? buttons.find(b => isCurrent(b))?.dataset.value;
    const enabled = button => !button.matches(':disabled');
    const container = group.closest('[data-pds-tabs]') || group.parentElement;
    const panels = new Map();
    if (!segmented && !navigation) buttons.forEach(button => {
      const oldId = button.getAttribute('aria-controls');
      const panel = oldId ? [...container.querySelectorAll('[id]')].find(el => el.id === oldId) : null;
      if (panel) { uniqueId(button, 'pds-tab'); uniqueId(panel, 'pds-panel'); button.setAttribute('aria-controls', panel.id); panel.setAttribute('aria-labelledby', button.id); panels.set(button, panel); }
    });
    // Content tabs share one readable surface: exit, replace, enter. No layout or skin changes.
    const surface = container.querySelector(':scope > .panes');
    const content = !segmented && surface && [...panels.values()].every(panel => panel.parentElement === surface) ? surface : null;
    const panelState = new Map([...panels.values()].map(panel => [panel, {inert: panel.inert, hidden: panel.getAttribute('aria-hidden')}]));
    let shown = null, desiredPanel = null, motion = null;
    function restorePanel(panel) {
      const state = panelState.get(panel);
      panel.inert = state.inert;
      if (state.hidden === null) panel.removeAttribute('aria-hidden'); else panel.setAttribute('aria-hidden', state.hidden);
    }
    function cancelMotion() {
      if (motion) { motion.onfinish = null; motion.cancel(); motion = null; }
    }
    function showPanel(panel) {
      panels.forEach(p => { p.hidden = p !== panel; restorePanel(p); });
      shown = panel;
    }
    function settleContent() { cancelMotion(); showPanel(desiredPanel); }
    function fade(from, to, finish) {
      const style = getComputedStyle(content), value = style.getPropertyValue('--pds-feedback').trim();
      const duration = parseFloat(value) * (value.endsWith('ms') ? 1 : 1000) * Math.abs(to - from);
      if (!Number.isFinite(duration) || duration <= 0) { finish(); return; }
      const animation = content.animate([{opacity: from}, {opacity: to}], {duration, easing: style.getPropertyValue('--pds-ease').trim() || 'linear', fill: 'both'});
      motion = animation;
      animation.onfinish = () => {
        if (!ctx.alive || motion !== animation) return;
        motion = null; animation.cancel(); finish();
      };
    }
    function changeContent(panel, immediate = false) {
      const opacity = content ? parseFloat(getComputedStyle(content).opacity) : 1;
      cancelMotion(); desiredPanel = panel;
      if (!content || immediate || reduced() || !panel || !content.getClientRects().length || typeof content.animate !== 'function') { showPanel(panel); return; }
      if (panel === shown) { restorePanel(panel); fade(opacity, 1, () => {}); return; }
      if (shown) { shown.inert = true; shown.setAttribute('aria-hidden', 'true'); }
      fade(opacity, 0, () => { showPanel(desiredPanel); fade(0, 1, () => {}); });
    }
    if (content) {
      const preference = matchMedia('(prefers-reduced-motion: reduce)');
      ctx.on(preference, 'change', () => { if (reduced()) settleContent(); });
      ctx.observe(new MutationObserver(() => { if (reduced()) settleContent(); }), document.documentElement, {attributes:true, attributeFilter:['data-motion']});
      ctx.cleanup(settleContent);
    }
    if (!navigation) group.setAttribute('role', segmented ? 'radiogroup' : 'tablist');
    /* scroll-cue:start */
    function syncScrollFade() {
      if (!group.matches('.pds-tabs,.pds-content-tabs>.bar,.pds-content-segment')) return;
      const max = Math.max(0, group.scrollWidth - group.clientWidth), x = Math.max(0, Math.min(max, group.scrollLeft));
      const fade = parseFloat(getComputedStyle(group).getPropertyValue('--pds-space-4')) || 16;
      group.style.setProperty('--pds-edge-start', String(1 - Math.min(1, x / fade)));
      group.style.setProperty('--pds-edge-end', String(1 - Math.min(1, Math.max(0, max - x) / fade)));
    }
    /* scroll-cue:end */
    function measure() {
      if (!ctx.alive) return;
      syncScrollFade(); /* scroll-cue:measure */
      const current = buttons.find(b => isCurrent(b));
      indicator.hidden = !current;
      if (!current) return;
      if (!group.getClientRects().length) return;
      const inset = segmented ? parseFloat(getComputedStyle(group).paddingLeft) : 0;
      indicator.style.width = current.offsetWidth + 'px';
      indicator.style.transform = 'translateX(' + (current.offsetLeft - inset) + 'px)';
    }
    function select(target, focus = false, notify = true) {
      const button = typeof target === 'string' ? buttons.find(b => b.dataset.value === target) : target;
      if (!ctx.alive || !button || !buttons.includes(button) || !enabled(button)) return false;
      const changed = !isCurrent(button);
      if ([...panels.values()].some(p => p.contains(document.activeElement) && p !== panels.get(button))) focus = true;
      buttons.forEach(b => { const active = b === button; if (navigation) { if (active) b.setAttribute(attr, 'page'); else b.removeAttribute(attr); b.tabIndex = 0; } else { b.setAttribute(attr, String(active)); b.tabIndex = active ? 0 : -1; } });
      if (changed || !shown) changeContent(panels.get(button) || null, !shown);
      if (field) { field.value = button.dataset.value; field.disabled = false; }
      if (focus) { button.focus({preventScroll:true}); if (group.scrollWidth > group.clientWidth) group.scrollLeft = Math.max(0,Math.min(button.offsetLeft,group.scrollWidth-group.clientWidth)); }
      measure();
      if (changed && notify) group.dispatchEvent(new CustomEvent('pds:select', {bubbles: true, detail: {value: button.dataset.value}}));
      return true;
    }
    function refresh() {
      const current = buttons.find(b => isCurrent(b) && enabled(b)) || buttons.find(enabled);
      if (current) select(current,false,false);
      else {buttons.forEach(b=>{b.tabIndex=-1;b.setAttribute(attr,'false');});changeContent(null,true);if(field){field.value='';field.disabled=true;}measure();}
    }
    let navigationTimer;
    buttons.forEach(button => {
      if (navigation) {
        ctx.on(button, 'click', e => {
          if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || button.hasAttribute('download') || (button.target && button.target !== '_self') || new URL(button.href).origin !== location.origin || reduced()) return;
          e.preventDefault(); ctx.cancelTimer(navigationTimer);
          if (button.href === location.href) { select(button, false, false); return; }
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
        const enabled = buttons.filter(b => !b.matches(':disabled')), i = enabled.indexOf(button);
        let next;
        if (['ArrowRight','ArrowDown'].includes(e.key)) next = enabled[(i + 1) % enabled.length];
        if (['ArrowLeft','ArrowUp'].includes(e.key)) next = enabled[(i + enabled.length - 1) % enabled.length];
        if (e.key === 'Home') next = enabled[0]; if (e.key === 'End') next = enabled.at(-1);
        if (next) { e.preventDefault(); select(next, true); }
      });
    });
    ctx.on(group, 'scroll', syncScrollFade, {passive: true});
    refresh();
    if (navigation) {
      group.dataset.navigationReady = 'false';
      const active=buttons.find(isCurrent);
      if(active && (active.offsetLeft < group.scrollLeft || active.offsetLeft+active.offsetWidth > group.scrollLeft+group.clientWidth)) { group.scrollLeft=Math.max(0,Math.min(active.offsetLeft,group.scrollWidth-group.clientWidth)); measure(); }
      ctx.frame(() => ctx.frame(() => { group.dataset.navigationReady = 'true'; }));
      ctx.on(window, 'pageshow', () => { ctx.cancelTimer(navigationTimer); select(initial, false, false); });
      ctx.cleanup(() => { delete group.dataset.navigationReady; });
    }
    if (field?.form) ctx.on(field.form, 'reset', e => {ctx.timeout(()=>{if(!e.defaultPrevented){select(initial,false,false);refresh();}},0);});
    ctx.observe(new MutationObserver(records=>{if(records.some(r=>buttons.includes(r.target)))refresh();}),group,{subtree:true,attributes:true,attributeFilter:['disabled']});
    if ('ResizeObserver' in window) {const observer=ctx.observe(new ResizeObserver(measure),group);buttons.forEach(button=>observer.observe(button));} else ctx.on(window, 'resize', measure);
    document.fonts?.ready.then(() => { if (ctx.alive) measure(); });
    return {select, refresh, getValue: () => buttons.find(b => isCurrent(b))?.dataset.value};
  });
  /* theme-picker:start */
  register('theme', '[data-pds-theme-picker]:has(> [data-pds-selection="segment"])', (slot, ctx) => {
    const root = slot.closest('.pds[data-pds-project]');
    const group = slot.querySelector('[data-pds-selection="segment"]');
    if (!root || !group) throw new Error('主题选择器需要项目根和分段控件');
    const control = get(group, 'selection');
    const initial = group.querySelector('[data-selection-value]').dataset.defaultValue;
    const key = 'pds:theme:' + (slot.dataset.pdsThemePicker || root.dataset.pdsProject);
    group.querySelectorAll('button').forEach(button => { button.title = button.textContent; });
    function apply(name, save = false) {
      if (!ctx.alive || typeof name !== 'string' || !control.select(name, false, false)) return false;
      const changed = root.dataset.pdsTheme !== name;
      root.dataset.pdsTheme = name;
      if (save) {
        try { localStorage.setItem(key, name); } catch { /* This view still works without storage. */ }
      }
      if (changed) {
        const fields = root.querySelectorAll('[data-pds-token-value]');
        if (fields.length) {
          const style = getComputedStyle(root);
          fields.forEach(field => { field.textContent = style.getPropertyValue('--pds-' + field.dataset.pdsTokenValue).trim(); });
        }
        root.dispatchEvent(new CustomEvent('pds:theme', {detail:{value:name}}));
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
      } catch { /* Storage is optional. */ }
      if (!apply(root.dataset.pdsTheme)) apply(initial);
    }
    ctx.on(group, 'pds:select', e => apply(e.detail.value, true));
    ctx.on(root, 'pds:theme', e => {
      if (control.getValue() !== e.detail.value) control.select(e.detail.value, false, false);
    });
    ctx.on(window, 'pageshow', e => { if (e.persisted) restore(); });
    ctx.on(window, 'storage', e => { if (e.key === key && !apply(e.newValue)) apply(initial); });
    const form = group.closest('form');
    if (form) ctx.on(form, 'reset', () => ctx.timeout(() => apply(root.dataset.pdsTheme), 0));
    restore();
    ctx.frame(() => ctx.frame(() => { slot.dataset.themeReady = ''; }));
    ctx.cleanup(() => { delete slot.dataset.themeReady; });
    return {getValue:control.getValue, setTheme:name => apply(name, true)};
  });
  /* theme-picker:end */
  /* sidebar:start */
  register('sidebar', '[data-pds-sidebar]', (side, ctx) => {
    const shell = side.parentElement, project = side.closest('[data-pds-project]')?.dataset.pdsProject;
    const name = side.dataset.pdsSidebar || side.id || 'left';
    const key = 'pds:sidebar:' + (project || location.pathname) + ':' + name;
    const property = '--pds-rail-choice', original = shell.style.getPropertyValue(property);
    const edge = document.createElement('div');
    edge.className = 'pds-splitter';
    edge.tabIndex = 0;
    edge.setAttribute('role','separator');
    edge.setAttribute('aria-orientation','vertical');
    edge.setAttribute('aria-controls',uniqueId(side,'pds-side'));
    edge.setAttribute('aria-label',side.getAttribute('aria-label') || '侧栏');
    side.append(edge);
    let drag = null, ratio = null;
    const width = () => side.getBoundingClientRect().width;
    function bounds() {
      const style = getComputedStyle(side);
      return [parseFloat(style.minWidth),parseFloat(style.maxWidth)];
    }
    function describe() {
      if (!width()) return;
      const [lo,hi] = bounds(), now = Math.round(width());
      edge.setAttribute('aria-valuemin',Math.round(lo));
      edge.setAttribute('aria-valuemax',Math.round(hi));
      edge.setAttribute('aria-valuenow',now);
      edge.setAttribute('aria-valuetext',now + ' 像素');
    }
    function apply(value) {
      if (ratio === value) return;
      side.dispatchEvent(new Event('pds:beforeresize'));
      ratio = value;
      shell.style.setProperty(property,value === null ? original : value + 'vw');
      side.dispatchEvent(new Event('pds:resize'));
    }
    function save() {
      try {
        if (ratio === null) localStorage.removeItem(key);
        else localStorage.setItem(key,String(ratio));
      } catch { /* The current layout remains usable without storage. */ }
    }
    function move(next) {
      const [lo,hi] = bounds();
      const px = Math.max(lo,Math.min(next,hi));
      if (Number.isFinite(px)) apply(px * 100 / innerWidth);
    }
    function finish(commit) {
      if (!drag) return;
      const {id,previous} = drag;
      drag = null;
      if (edge.hasPointerCapture(id)) edge.releasePointerCapture(id);
      if (commit) save();
      else apply(previous);
    }
    function reset() { finish(false); apply(null); save(); }
    ctx.on(edge,'pointerdown',e => {
      if (drag || e.button !== 0 || !e.isPrimary) return;
      e.preventDefault();
      edge.setPointerCapture(e.pointerId);
      drag = {id:e.pointerId,x:e.clientX,start:width(),previous:ratio};
    });
    ctx.on(edge,'pointermove',e => {
      if (drag?.id === e.pointerId) move(drag.start + e.clientX - drag.x);
    });
    ctx.on(edge,'pointerup',e => { if (drag?.id === e.pointerId) finish(true); });
    for (const event of ['pointercancel','lostpointercapture']) {
      ctx.on(edge,event,e => { if (drag?.id === e.pointerId) finish(false); });
    }
    ctx.on(window,'blur',() => finish(false));
    ctx.on(window,'keydown',e => {
      if (drag && e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); finish(false); }
    },true);
    ctx.on(edge,'dblclick',reset);
    ctx.on(edge,'keydown',e => {
      if (drag || e.altKey || e.ctrlKey || e.metaKey) return;
      const step = e.shiftKey ? 32 : 8;
      const offsets = {ArrowLeft:-step,ArrowRight:step,Home:-Infinity,End:Infinity};
      if (e.key === 'Enter') reset();
      else if (Object.hasOwn(offsets,e.key)) { move(width() + offsets[e.key]); save(); }
      else return;
      e.preventDefault(); e.stopPropagation();
    });
    try {
      const value = Number(localStorage.getItem(key));
      if (value > 0 && value < 100) apply(value);
    } catch { /* Use the project default. */ }
    ctx.on(window,'resize',describe);
    ctx.observe(new ResizeObserver(describe),side);
    ctx.cleanup(() => {
      finish(false);
      shell.style.setProperty(property,original);
      edge.remove();
    });
    describe();
    return {reset};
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
      if (!text || reduced()) { current.title = current.textContent; return; }
      delay = ctx.timeout(() => scrollText(text), 240);
    }
    function scrollText(text) {
      if (!current?.clientWidth || !current.contains(text)) return;
      current.dataset.pdsReveal = '';
      const distance = text.getBoundingClientRect().width - current.getBoundingClientRect().width;
      if (distance <= 0) { stop(); return; }
      animation = text.animate([{transform:'translateX(0)'},{transform:'translateX(-' + distance + 'px)'}], {
        duration:Math.max(650,distance * 26), easing:'cubic-bezier(.22,.12,.78,.88)', fill:'forwards'
      });
    }
    const size = new ResizeObserver(reveal);
    function update() {
      const row = hover || focus;
      const next = row?.matches('.pds-title') ? row : row?.querySelector('.pds-title');
      if (next === current) return;
      size.disconnect(); stop(); current = next;
      if (!current) return;
      oldTitle = current.getAttribute('title');
      size.observe(current);
    }
    ctx.on(list,'pointerenter',e => {
      if (e.pointerType !== 'touch' && e.target.matches(selector)) { hover = e.target; update(); }
    },true);
    ctx.on(list,'pointerleave',e => { if (e.target === hover) { hover = null; update(); } },true);
    ctx.on(list,'focusin',e => {
      if (document.documentElement.dataset.pdsFocus === 'keyboard' && e.target.matches(selector)) {
        hover = null; focus = e.target; update();
      }
    });
    ctx.on(list,'focusout',e => { if (e.target === focus) { focus = null; update(); } });
    ctx.on(list,'pointerdown',() => { focus = null; update(); });
    ctx.observe(new MutationObserver(changes => {
      if (hover && !list.contains(hover)) hover = null;
      if (focus && !list.contains(focus)) focus = null;
      update();
      if (current && changes.some(change => current.contains(change.target))) reveal();
    }),list,{childList:true,characterData:true,subtree:true});
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'),'change',reveal);
    ctx.observe(new MutationObserver(reveal),document.documentElement,{attributes:true,attributeFilter:['data-motion']});
    ctx.cleanup(() => { size.disconnect(); stop(); });
    return {refresh:reveal};
  });
  /* sidebar:end */
  /* copy-feedback:start — stable action, one result line and cancellable completion. */
  register('copy-feedback', '[data-pds-copy]', (button, ctx) => {
    const group = button.closest('[data-pds-copy-group]') || button.parentElement;
    const status = document.createElement('span'); status.className = 'pds-copy-status'; status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite'); group.append(status);
    let request = 0, timer;
    ctx.cleanup(() => { request++; status.remove(); });
    return {async copy(text) {
      const current = ++request; ctx.cancelTimer(timer); status.textContent = ''; let success;
      try { await navigator.clipboard.writeText(text); success = true; } catch { success = false; }
      if (ctx.alive && current === request) {
        status.textContent = success ? '已复制到剪贴板' : '未能复制，请重试。'; status.dataset.result = success ? 'success' : 'error';
        if (success) timer = ctx.timeout(() => { status.textContent = ''; delete status.dataset.result; }, 3200);
      }
      return success;
    }};
  });
  async function copy(text, button) {
    if (button) return create('copy-feedback', button).copy(text);
    try { await navigator.clipboard.writeText(text); return true; } catch { return false; }
  }
  /* copy-feedback:end */
  function replay(element, className = 'run') { element.classList.remove(className); void element.offsetWidth; element.classList.add(className); }
  // Quiet native scrollbar policy shares this root's lifecycle; no synthetic wheel/drag implementation.
  register('quiet-scrollbars','.pds',(root,ctx)=>{
    const owner=root===document.body||root===document.documentElement,html=document.documentElement,active=new Map();
    const initialEdge=html.getAttribute('data-pds-scroll-edge'),initialInk=html.style.getPropertyValue('--pds-scrollbar-thumb');
    function restore(node,entry){ctx.cancelTimer(entry.timer);if(entry.previous===null)node.removeAttribute('data-pds-scrolling');else node.setAttribute('data-pds-scrolling',entry.previous);active.delete(node);}
    function paintPageInk(){html.style.setProperty('--pds-scrollbar-thumb',getComputedStyle(root).getPropertyValue('--pds-control-line').trim());}
    function activity(node){if(!ctx.alive||!node||!(node.scrollHeight>node.clientHeight+1||node.scrollWidth>node.clientWidth+1))return;let entry=active.get(node);if(!entry){entry={previous:node.getAttribute('data-pds-scrolling'),timer:null};active.set(node,entry);}ctx.cancelTimer(entry.timer);if(node===html)paintPageInk();node.setAttribute('data-pds-scrolling','true');entry.timer=ctx.timeout(()=>restore(node,entry),700);}
    ctx.on(root,'scroll',e=>{if(e.target!==document&&e.target?.closest?.('.pds')===root)activity(e.target);},true);
    if(owner){
      ctx.on(document,'scroll',e=>{if(e.target===document)activity(html);},true);
      ctx.on(root,'pointermove',e=>{if(e.pointerType!=='mouse'){html.setAttribute('data-pds-scroll-edge','false');return;}const vertical=html.scrollHeight>html.clientHeight+1&&e.clientX>=html.clientWidth-12,horizontal=html.scrollWidth>html.clientWidth+1&&e.clientY>=html.clientHeight-12;const edge=Boolean(vertical||horizontal);if(edge)paintPageInk();html.setAttribute('data-pds-scroll-edge',String(edge));});
      ctx.on(root,'pointerleave',()=>html.setAttribute('data-pds-scroll-edge','false'));
      ctx.on(window,'blur',()=>html.setAttribute('data-pds-scroll-edge','false'));
    }
    ctx.cleanup(()=>{for(const [node,entry] of active)restore(node,entry);if(owner){if(initialEdge===null)html.removeAttribute('data-pds-scroll-edge');else html.setAttribute('data-pds-scroll-edge',initialEdge);if(initialInk)html.style.setProperty('--pds-scrollbar-thumb',initialInk);else html.style.removeProperty('--pds-scrollbar-thumb');}});
    return {getActive:()=>active.size};
  });
  window.PersonalDesign = {version: release, release, mount, destroy, register, create, get, reduced, copy, replay, setVisible};
})();
