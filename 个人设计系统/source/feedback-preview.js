/* Explicit local preview actions; business adopters bind their own actual results. */
document.querySelectorAll('[data-pds-feedback]').forEach(root => {
  const kind = root.dataset.pdsFeedback;
  if (kind === 'copy-button' && root.dataset.copyText === '__CURRENT_PAGE__')
    root.dataset.copyText = location.href;
  if (['skeleton', 'loading-button', 'confetti'].includes(kind))
    root.addEventListener('pds:action', e => {
      if (e.target !== root) return;
      const expected = kind === 'skeleton' ? 'load' : 'submit';
      if (e.detail.action !== expected) return;
      if (kind === 'confetti') {
        root.dataset.previewSubmitted = 'true';
        e.detail.respondWith(true);
        return;
      }
      e.detail.respondWith(
        new Promise(resolve => {
          const timer = setTimeout(
            () => {
              root.dataset.previewCompleted = 'true';
              resolve(true);
            },
            kind === 'skeleton' ? 900 : 1500
          );
          e.detail.signal.addEventListener(
            'abort',
            () => {
              clearTimeout(timer);
              resolve(false);
            },
            { once: true }
          );
        })
      );
    });
  if (kind === 'password-strength') {
    const descriptions = [
      '',
      '至少 8 位，加个大写字母',
      '再加 1 位就能到「强」',
      '不错，再加个符号更稳',
      '可以了，这个很稳'
    ];
    root.querySelector('[data-strength-next]')?.addEventListener('click', () => {
      const handle = PersonalDesign.get(root, 'password-strength'),
        level = (handle.getLevel() % 4) + 1;
      handle.setLevel(level, descriptions[level]);
    });
  }
  if (kind === 'notification-badge')
    root.addEventListener('pds:activate', e => {
      if (e.target === root) {
        const handle = PersonalDesign.get(root, 'notification-badge');
        handle.setCount(handle.getCount() >= 9 ? 1 : handle.getCount() + 1);
      }
    });
  if (kind === 'stepper' && !root.querySelector('[data-step-previous]')) {
    root.addEventListener('pds:step', () => {
      const next = root.querySelector('[data-step-next]');
      if (next) next.disabled = false;
    });
    root.querySelector('[data-step-next]')?.addEventListener('click', e => {
      const handle = PersonalDesign.get(root, 'stepper'),
        last = root.querySelectorAll('.st').length - 1;
      if (handle?.getIndex() === last) {
        e.preventDefault();
        e.stopImmediatePropagation();
        handle.setIndex(0);
      }
    });
  }
});
