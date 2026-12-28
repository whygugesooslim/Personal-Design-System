import { PersonalDesign } from "./runtime.js";
(() => {
  const unique = PersonalDesign.uniqueId;
  const emit = (root, type, detail) =>
    root.dispatchEvent(new CustomEvent('pds:' + type, { bubbles: true, detail }));
  PersonalDesign.register(
    'validation-field',
    '[data-pds-feedback="validation-field"]',
    (root, ctx, options) => {
      const form = root.querySelector('.d-shake'),
        input = form.querySelector('input'),
        error = root.querySelector('[data-field-error]'),
        button = root.querySelector('[data-field-submit]'),
        originalDisabled = button?.disabled;
      unique(root, 'pds-validation');
      unique(input, root.id + '-input');
      unique(error, root.id + '-error');
      const label = form.querySelector('label');
      if (label) label.htmlFor = input.id;
      let pending = null;
      function finish() {
        const controller = pending;
        pending = null;
        root.removeAttribute('aria-busy');
        if (button) button.disabled = originalDisabled;
        return controller;
      }
      function cancel() {
        if (!pending) return false;
        finish().abort();
        return true;
      }
      function clear() {
        form.classList.remove('bad');
        input.removeAttribute('aria-invalid');
        input.removeAttribute('aria-describedby');
        error.textContent = '';
      }
      function paint(valid, message) {
        if (valid) clear();
        else {
          error.textContent = message || root.dataset.message;
          input.setAttribute('aria-invalid', 'true');
          input.setAttribute('aria-describedby', error.id);
          form.classList.remove('bad');
          void form.offsetWidth;
          form.classList.add('bad');
        }
        emit(root, 'validation', { valid, value: input.value, name: input.name });
      }
      async function validate() {
        if (!ctx.alive || pending || input.matches(':disabled')) return false;
        const controller = new AbortController(),
          { signal } = controller,
          value = input.value;
        pending = controller;
        try {
          const handler = options.onValidate
            ? { onAction: () => options.onValidate(value, { root, input, signal }) }
            : {};
          const response = ctx.requestAction(root, handler, 'validate', signal, { value, name: input.name });
          if (pending !== controller) return false;
          const validation = response ?? { valid: input.validity.valid, message: root.dataset.message };
          root.setAttribute('aria-busy', 'true');
          if (button) button.disabled = true;
          const result = await validation;
          if (pending !== controller) return false;
          if (input.value !== value) {
            finish();
            return false;
          }
          const valid = typeof result === 'boolean' ? result : result?.valid;
          if (typeof valid !== 'boolean') throw new Error('校验结果无效，请重试。');
          finish();
          paint(valid, result?.message);
          return valid;
        } catch (e) {
          if (pending !== controller) return false;
          finish();
          paint(false, e?.message || PersonalDesign.message(root, 'validation-error', '校验未完成，请重试。'));
          return false;
        }
      }
      if (button) {
        ctx.on(form, 'submit', e => {
          e.preventDefault();
          validate();
        });
      } else {
        // Use the host's native validation and submission. Never insert a second form.
        ctx.on(input, 'invalid', () => paint(false, root.dataset.message));
        ctx.on(input, 'blur', () => {
          if (input.value && !input.validity.valid && !input.hasAttribute('aria-invalid')) validate();
        });
      }
      function clearError() {
        if (!ctx.alive) return false;
        clear();
        cancel();
        return true;
      }
      ctx.on(input, 'input', clearError);
      if (input.form) ctx.on(input.form, 'reset', e =>
        ctx.frame(() => {
          if (!e.defaultPrevented) clearError();
        })
      );
      ctx.cleanup(cancel);
      return {
        validate,
        getValue: () => input.value,
        clearError,
        cancel() {
          return ctx.alive ? cancel() : false;
        }
      };
    }
  );
  PersonalDesign.register('floating-field', '[data-pds-feedback="floating-field"]', (root, ctx) => {
    const input = root.querySelector('input'),
      label = root.querySelector('label');
    unique(root, 'pds-floating');
    unique(input, root.id + '-input');
    label.htmlFor = input.id;
    return {
      getValue: () => input.value,
      setValue(value) {
        if (!ctx.alive || typeof value !== 'string') return false;
        input.value = value;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        return true;
      }
    };
  });
  PersonalDesign.register('password-strength', '[data-pds-feedback="password-strength"]', (root, ctx) => {
    const view = root.querySelector('.d-pass'),
      bars = [...view.querySelectorAll('.bars i')],
      label = view.querySelector('.plabel b'),
      description = view.querySelector('.plabel span'),
      labels = ['待评估', '弱', '中', '强', '很强'].map((text, i) => root.dataset['level-' + i] || text),
      colors = [
        'var(--pds-muted)',
        'var(--pds-danger)',
        'var(--pds-warning)',
        'var(--pds-accent)',
        'var(--pds-ink)'
      ];
    let level = Number(root.dataset.level);
    function setLevel(next, text = '') {
      if (!ctx.alive || !Number.isInteger(next) || next < 0 || next > 4 || typeof text !== 'string')
        return false;
      level = next;
      root.dataset.level = String(level);
      view.dataset.level = String(level);
      view.setAttribute('aria-valuenow', String(level));
      view.setAttribute('aria-valuetext', labels[level]);
      bars.forEach((bar, i) => (bar.style.background = i < level ? colors[level] : 'var(--pds-line)'));
      label.textContent = labels[level];
      label.style.color = colors[level];
      description.textContent = text;
      emit(root, 'strength', { level });
      return true;
    }
    setLevel(level, root.dataset.description || '');
    return { setLevel, getLevel: () => level };
  });
  PersonalDesign.register('autocomplete', '[data-pds-feedback="autocomplete"]', (root, ctx, options) => {
    const input = root.querySelector('[role=combobox]'),
      list = root.querySelector('[role=listbox]'),
      field = root.querySelector('[data-auto-value]'),
      status = root.querySelector('[data-query-status]'),
      minimum = Number(root.dataset.minimum);
    unique(root, 'pds-autocomplete');
    unique(input, root.id + '-input');
    unique(list, root.id + '-list');
    input.setAttribute('aria-controls', list.id);
    function records(data) {
      if (!Array.isArray(data)) throw new Error('查询结果无效，请重试。');
      const seen = new Set();
      return data.map(item => {
        if (
          !item ||
          typeof item.value !== 'string' ||
          !item.value ||
          seen.has(item.value) ||
          typeof item.label !== 'string'
        )
          throw new Error('查询结果无效，请重试。');
        seen.add(item.value);
        return { value: item.value, label: item.label, disabled: Boolean(item.disabled) };
      });
    }
    let items = records(JSON.parse(root.querySelector('[data-auto-items]').textContent)),
      current = [],
      index = 0,
      dismissed = true,
      composing = false,
      pending = null,
      lastTerm = '';
    function stop() {
      const controller = pending;
      pending = null;
      root.removeAttribute('aria-busy');
      input.removeAttribute('aria-busy');
      return controller;
    }
    function close() {
      const cancelled = stop();
      dismissed = true;
      if (!list.hidden) list.hidden = true;
      input.setAttribute('aria-expanded', 'false');
      input.removeAttribute('aria-activedescendant');
      if (!status.hidden) status.hidden = true;
      status.textContent = '';
      cancelled?.abort();
    }
    function engaged() {
      return (
        ctx.alive &&
        document.activeElement === input &&
        !dismissed &&
        !composing &&
        !input.matches(':disabled') &&
        root.getClientRects().length > 0
      );
    }
    function paint() {
      const term = input.value.trim().toLowerCase(),
        open = engaged() && term.length >= minimum && current.some(v => !v.disabled);
      list.replaceChildren();
      current.forEach((item, i) => {
        const li = document.createElement('li');
        li.id = list.id + '-option-' + i;
        li.dataset.index = String(i);
        li.setAttribute('role', 'option');
        li.setAttribute('aria-selected', String(i === index));
        li.setAttribute('aria-disabled', String(item.disabled));
        li.classList.toggle('on', i === index);
        const found = item.label.toLowerCase().indexOf(term);
        if (found < 0) li.textContent = item.label;
        else {
          li.append(item.label.slice(0, found));
          const b = document.createElement('b');
          b.textContent = item.label.slice(found, found + term.length);
          li.append(b, item.label.slice(found + term.length));
        }
        list.append(li);
      });
      list.hidden = !open;
      input.setAttribute('aria-expanded', String(open));
      if (open) {
        const active = list.children[index];
        input.setAttribute('aria-activedescendant', active.id);
        if (active.offsetTop < list.scrollTop) list.scrollTop = active.offsetTop;
        else if (active.offsetTop + active.offsetHeight > list.scrollTop + list.clientHeight)
          list.scrollTop = active.offsetTop + active.offsetHeight - list.clientHeight;
      } else input.removeAttribute('aria-activedescendant');
    }
    async function query(value) {
      if (!ctx.alive) return false;
      if (typeof value === 'string') input.value = value;
      const cancelled = stop();
      dismissed = false;
      const text = input.value.trim(),
        term = text.toLowerCase();
      if (composing || input.matches(':disabled') || term.length < minimum) {
        list.hidden = true;
        input.setAttribute('aria-expanded', 'false');
        input.removeAttribute('aria-activedescendant');
        status.hidden = true;
        cancelled?.abort();
        return false;
      }
      const controller = new AbortController(),
        { signal } = controller;
      pending = controller;
      cancelled?.abort();
      if (pending !== controller) return false;
      try {
        const handler = options.onQuery
          ? { onAction: () => options.onQuery(text, { root, signal }) }
          : {};
        const response = ctx.requestAction(root, handler, 'query', signal, { query: text });
        if (pending !== controller) return false;
        if (response) {
          list.hidden = true;
          input.setAttribute('aria-expanded', 'false');
          input.removeAttribute('aria-activedescendant');
          root.setAttribute('aria-busy', 'true');
          input.setAttribute('aria-busy', 'true');
          status.textContent = root.dataset.loadingLabel || PersonalDesign.message(root, 'searching', '正在查找…');
          status.hidden = false;
        }
        const result = await (response ?? items.filter(v => v.label.toLowerCase().includes(term)));
        if (pending !== controller) return false;
        if (input.value.trim().toLowerCase() !== term) {
          close();
          return false;
        }
        current = records(result);
        stop();
        lastTerm = term;
        index = Math.max(
          0,
          current.findIndex(v => !v.disabled)
        );
        status.textContent = current.length ? '' : root.dataset.emptyLabel || PersonalDesign.message(root, 'no-options', '没有匹配的选项');
        status.hidden = Boolean(current.length) || !engaged();
        paint();
        return true;
      } catch (error) {
        if (pending !== controller) return false;
        stop();
        current = [];
        paint();
        status.textContent = error?.message || root.dataset.errorLabel || PersonalDesign.message(root, 'search-error', '查找未完成，请重试。');
        status.hidden = !engaged();
        return false;
      }
    }
    function choose(item) {
      if (!item || item.disabled || !ctx.alive) return;
      input.value = item.label;
      field.value = item.value;
      close();
      input.dispatchEvent(new Event('change', { bubbles: true }));
      field.dispatchEvent(new Event('change', { bubbles: true }));
      emit(root, 'choose', { value: item.value, label: item.label });
    }
    ctx.on(input, 'input', () => {
      field.value = '';
      index = 0;
      if (!composing) query();
    });
    ctx.on(input, 'focus', () => {
      if (!composing) query();
    });
    ctx.on(input, 'blur', close);
    ctx.on(input, 'compositionstart', () => {
      composing = true;
      close();
    });
    ctx.on(input, 'compositionend', () => {
      composing = false;
      index = 0;
      query();
    });
    ctx.on(document, 'pointerdown', e => {
      if (!root.contains(e.target)) close();
    });
    ctx.on(list, 'pointerdown', e => {
      if (e.target.closest('[role=option]')) e.preventDefault();
    });
    ctx.on(list, 'click', e => {
      const option = e.target.closest('[role=option]');
      if (option && !list.hidden) choose(current[Number(option.dataset.index)]);
    });
    ctx.on(input, 'keydown', e => {
      if (composing || e.isComposing) return;
      if (e.key === 'Escape') {
        if (!list.hidden || !status.hidden) {
          e.preventDefault();
          e.stopPropagation();
        }
        close();
        return;
      }
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        if (!current.some(v => !v.disabled) || lastTerm !== input.value.trim().toLowerCase()) {
          query();
          return;
        }
        e.preventDefault();
        const enabled = current.map((v, i) => (v.disabled ? -1 : i)).filter(i => i >= 0);
        index = list.hidden
          ? e.key === 'ArrowDown'
            ? enabled[0]
            : enabled[enabled.length - 1]
          : enabled[
              (enabled.indexOf(index) + (e.key === 'ArrowDown' ? 1 : -1) + enabled.length) % enabled.length
            ];
        dismissed = false;
        paint();
      } else if (e.key === 'Enter' && !list.hidden) {
        e.preventDefault();
        choose(current[index]);
      }
    });
    const form = root.closest('form');
    if (form)
      ctx.on(form, 'reset', e =>
        ctx.frame(() => {
          if (!e.defaultPrevented) close();
        })
      );
    ctx.observe(
      new MutationObserver(() => {
        if (input.matches(':disabled') || root.closest('[hidden],[inert]')) close();
      }),
      root.closest('form,fieldset') || root,
      { attributes: true, subtree: true, attributeFilter: ['disabled', 'hidden', 'inert'] }
    );
    ctx.cleanup(close);
    close();
    return {
      query,
      close() {
        if (!ctx.alive) return false;
        close();
        return true;
      },
      cancel() {
        if (!ctx.alive) return false;
        close();
        return true;
      },
      getValue: () => input.value,
      getSelectedValue: () => field.value,
      setItems(data) {
        if (!ctx.alive) return false;
        let next;
        try {
          next = records(data);
        } catch {
          return false;
        }
        items = next;
        if (document.activeElement === input) query();
        else close();
        return true;
      }
    };
  });
})();
