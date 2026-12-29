(() => {
  const glyphs = text =>
    Intl.Segmenter
      ? [...new Intl.Segmenter('zh', { granularity: 'grapheme' }).segment(text)].map(x => x.segment)
      : Array.from(text);
  function watch(root, ctx, finish) {
    const check = () => {
      if (PersonalDesign.reduced() || document.hidden || root.closest('[hidden],[inert]')) finish();
    };
    ctx.on(matchMedia('(prefers-reduced-motion: reduce)'), 'change', check);
    ctx.observe(new MutationObserver(check), document.documentElement, {
      attributes: true,
      attributeFilter: ['data-motion']
    });
    ctx.observe(new MutationObserver(check), root.parentElement || root, {
      attributes: true,
      subtree: true,
      attributeFilter: ['hidden', 'inert']
    });
    ctx.on(document, 'visibilitychange', check);
  }
  function visibleAuto(root, node, ctx, replay) {
    if (root.dataset.auto === 'true') {
      const io = ctx.observe(
        new IntersectionObserver(
          es => {
            if (es.some(e => e.isIntersecting)) {
              replay();
              io.disconnect();
            }
          },
          { threshold: 0.4 }
        ),
        node
      );
    }
  }
  PersonalDesign.register('text-scramble', '[data-pds-sequence="text-scramble"]', (root, ctx) => {
    const button = root.querySelector('.d-scr'),
      node = button.querySelector('span');
    let text = root.dataset.text,
      frame = null,
      playing = false,
      token = 0,
      inlineSize = node.style.inlineSize,
      whiteSpace = node.style.whiteSpace,
      lastWidth = button.clientWidth;
    const kind = g =>
      /\p{Script=Han}/u.test(g) ? 'han' : /[A-Za-z]/.test(g) ? 'latin' : /^\d$/.test(g) ? 'digit' : 'literal';
    function finish() {
      ctx.cancelFrame(frame);
      frame = null;
      node.textContent = text;
      node.style.inlineSize = inlineSize;
      node.style.whiteSpace = whiteSpace;
      playing = false;
      root.dataset.state = 'settled';
    }
    function replay() {
      if (!ctx.alive || playing) return false;
      token++;
      finish();
      if (PersonalDesign.reduced() || document.hidden || root.closest('[hidden],[inert]')) return true;
      const target = glyphs(text),
        current = token;
      if (
        !target.some(g => kind(g) !== 'literal') ||
        target.some(g => /\p{Letter}/u.test(g) && kind(g) === 'literal')
      )
        return true;
      const rect = node.getBoundingClientRect(),
        style = getComputedStyle(node),
        line = parseFloat(style.lineHeight) || parseFloat(style.fontSize) * 1.2;
      inlineSize = node.style.inlineSize;
      whiteSpace = node.style.whiteSpace;
      node.style.inlineSize = rect.width + 'px';
      if (rect.height < line * 1.5) node.style.whiteSpace = 'nowrap';
      lastWidth = button.clientWidth;
      const fragment = document.createDocumentFragment(),
        slots = [],
        words = [];
      let word = null;
      for (const g of target) {
        const type = kind(g);
        if (type === 'literal') {
          word = null;
          fragment.append(document.createTextNode(g));
          continue;
        }
        let parent = fragment;
        if (type === 'latin' || type === 'digit') {
          if (!word) {
            word = document.createElement('span');
            word.className = 'pds-scramble-word';
            words.push(word);
            fragment.append(word);
          }
          parent = word;
        } else word = null;
        const cell = document.createElement('span'),
          base = document.createElement('span'),
          live = document.createElement('span');
        cell.className = 'pds-scramble-glyph';
        base.className = 'pds-scramble-base';
        live.className = 'pds-scramble-live';
        base.textContent = g;
        live.textContent = g;
        cell.append(base, live);
        parent.append(cell);
        slots.push({ g, type, cell, live, active: false, changed: -Infinity });
      }
      node.replaceChildren(fragment);
      words.forEach(w => {
        if (w.scrollWidth > w.clientWidth + 1) w.style.whiteSpace = 'normal';
      });
      const chinese = [...new Set(slots.filter(s => s.type === 'han').map(s => s.g))],
        duration = Math.min(1600, Math.max(900, 400 + slots.length * 32));
      let start = null;
      playing = true;
      root.dataset.state = 'playing';
      function tick(t) {
        if (!ctx.alive || current !== token) return;
        if (start === null) start = t;
        const elapsed = t - start,
          reveal = Math.floor(Math.min(1, elapsed / duration) * slots.length);
        slots.forEach((slot, i) => {
          const active = elapsed < duration && i >= reveal;
          if (active) {
            if (!slot.active || elapsed - slot.changed >= 80) {
              const pool =
                slot.type === 'han'
                  ? chinese
                  : slot.type === 'digit'
                    ? [...'0123456789']
                    : [
                        ...(slot.g === slot.g.toUpperCase()
                          ? 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                          : 'abcdefghijklmnopqrstuvwxyz')
                      ];
              const alternatives = pool.filter(g => g !== slot.g);
              slot.live.textContent = alternatives.length
                ? alternatives[Math.floor(Math.random() * alternatives.length)]
                : slot.g;
              slot.changed = elapsed;
            }
            slot.cell.setAttribute('data-scrambling', '');
          } else {
            slot.cell.removeAttribute('data-scrambling');
            slot.live.textContent = slot.g;
          }
          slot.active = active;
        });
        if (elapsed < duration + 110) frame = ctx.frame(tick);
        else finish();
      }
      frame = ctx.frame(tick);
      return true;
    }
    ctx.observe(
      new ResizeObserver(() => {
        const width = button.clientWidth;
        if (playing && Math.abs(width - lastWidth) > 0.5) {
          token++;
          finish();
        }
        lastWidth = width;
      }),
      button
    );
    ctx.on(button, 'mouseenter', replay);
    ctx.on(button, 'click', replay);
    watch(root, ctx, () => {
      token++;
      finish();
    });
    visibleAuto(root, button, ctx, replay);
    ctx.cleanup(() => {
      token++;
      finish();
    });
    return {
      replay,
      cancel() {
        if (!ctx.alive) return false;
        token++;
        finish();
        return true;
      },
      setText(next) {
        if (!ctx.alive || typeof next !== 'string') return false;
        token++;
        text = next;
        root.dataset.text = text;
        button.setAttribute('aria-label', text);
        finish();
        return true;
      },
      getText: () => text,
      getPlaying: () => playing
    };
  });
  PersonalDesign.register('masked-lines', '[data-pds-sequence="masked-lines"]', (root, ctx) => {
    const surface = root.querySelector('.d-rev');
    let timer = null,
      token = 0;
    function finish() {
      ctx.cancelTimer(timer);
      surface.classList.remove('in');
      surface.dataset.settled = 'true';
      root.dataset.state = 'settled';
    }
    function replay() {
      if (!ctx.alive) return false;
      token++;
      ctx.cancelTimer(timer);
      surface.classList.remove('in');
      delete surface.dataset.settled;
      void surface.offsetWidth;
      if (PersonalDesign.reduced() || document.hidden || root.closest('[hidden],[inert]')) {
        finish();
        return true;
      }
      surface.classList.add('in');
      root.dataset.state = 'playing';
      const now = token;
      timer = ctx.timeout(
        () => {
          if (now === token) finish();
        },
        850 + Math.max(0, surface.children.length - 1) * 90
      );
      return true;
    }
    ctx.on(surface, 'click', replay);
    ctx.on(surface, 'keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        replay();
      }
    });
    watch(root, ctx, () => {
      token++;
      finish();
    });
    visibleAuto(root, surface, ctx, replay);
    if (root.dataset.auto !== 'true') finish();
    ctx.cleanup(() => {
      token++;
      finish();
    });
    return {
      replay,
      cancel() {
        if (!ctx.alive) return false;
        token++;
        finish();
        return true;
      }
    };
  });
  PersonalDesign.register('typewriter', '[data-pds-sequence="typewriter"]', (root, ctx) => {
    const surface = root.querySelector('.d-type'),
      button = surface.querySelector('.tw'),
      span = button.querySelector('span');
    let text = root.dataset.text,
      playing = false;
    function measure() {
      if (!ctx.alive) return false;
      const previous = span.style.whiteSpace;
      span.style.whiteSpace = 'nowrap';
      const range = document.createRange();
      range.selectNodeContents(span);
      // The animated border-box must fit the text and the cursor even with a smaller width hint.
      const natural = range.getBoundingClientRect().width + (button.offsetWidth - button.clientWidth);
      span.style.whiteSpace = previous;
      const width = Math.max(Number(root.dataset.textWidth) || 0, Math.ceil(natural)),
        steps = Number(root.dataset.steps) || Math.max(1, glyphs(text).length);
      surface.style.setProperty('--pds-type-width', width + 'px');
      surface.style.setProperty('--pds-type-steps', steps);
      const available = Math.max(0, surface.clientWidth - 32);
      surface.toggleAttribute('data-overflow', natural > available && available > 0);
      return natural <= available;
    }
    function finish() {
      surface.classList.remove('run');
      playing = false;
      root.dataset.state = 'settled';
    }
    // Equal steps in pixels can cut through a wide character in mixed Chinese/Latin text.
    // Keep explicit timing/width hints and the CSS fallback. Only measure short, fitting text.
    function alignSteps() {
      if (Number(root.dataset.steps) || Number(root.dataset.textWidth) || !text || !Intl.Segmenter ||
          span.firstChild?.data !== text) return;
      const typing = button.getAnimations?.().find(a => a.animationName === 'pds-measured-type');
      if (!typing?.effect?.setKeyframes) return;
      const range = document.createRange(), border = button.offsetWidth - button.clientWidth;
      const widths = [0];
      let end = 0;
      range.setStart(span.firstChild, 0);
      for (const glyph of glyphs(text)) {
        end += glyph.length;
        range.setEnd(span.firstChild, end);
        widths.push(Math.ceil(range.getBoundingClientRect().width + border));
      }
      const frame = (width, offset) => ({ width: width + 'px', offset, easing: 'step-end' });
      const count = widths.length - 1;
      typing.effect.setKeyframes([
        ...widths.map((w, i) => frame(w, 0.4 * (i / count))),
        ...widths.reverse().map((w, i) => frame(w, 0.75 + 0.25 * (i / count)))
      ]);
    }
    function replay() {
      if (!ctx.alive) return false;
      finish();
      const fits = measure();
      void surface.offsetWidth;
      if (
        !PersonalDesign.reduced() &&
        !document.hidden &&
        !root.closest('[hidden],[inert]') &&
        fits
      ) {
        surface.classList.add('run');
        alignSteps();
        playing = true;
        root.dataset.state = 'playing';
      }
      return true;
    }
    ctx.on(button, 'click', replay);
    ctx.observe(
      new ResizeObserver(() => {
        const fits = measure();
        if (!fits) finish();
      }),
      surface
    );
    ctx.on(window, 'resize', measure);
    document.fonts?.ready.then(() => {
      if (ctx.alive && measure() && playing) alignSteps();
    });
    watch(root, ctx, finish);
    measure();
    visibleAuto(root, surface, ctx, replay);
    ctx.cleanup(finish);
    return {
      replay,
      cancel() {
        if (!ctx.alive) return false;
        finish();
        return true;
      },
      setText(next) {
        if (!ctx.alive || typeof next !== 'string') return false;
        text = next;
        root.dataset.text = text;
        span.textContent = text;
        button.setAttribute('aria-label', text);
        finish();
        measure();
        return true;
      },
      getText: () => text,
      getPlaying: () => playing
    };
  });
})();
