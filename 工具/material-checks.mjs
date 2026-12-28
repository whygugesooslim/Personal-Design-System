// Runs only in the browser suite, against the actual gallery and its event handlers.
export function installMaterialChecks() {
  const passed = [];
  const frame = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const key = (el, key, options = {}) =>
    el.dispatchEvent(new KeyboardEvent('keydown', {key, bubbles: true, cancelable: true, ...options}));
  async function test(ids, exercise) {
    for (const id of [ids].flat()) {
      const name = 'effect-' + String(id).padStart(2, '0');
      const root = document.querySelector('#' + name + ' [data-material="' + name + '"]');
      if (!root?.getClientRects().length) throw Error(name + ' 未命中可见演示');
      root.scrollIntoView({block:'center', behavior:'instant'});
      await frame();
      let checked = false;
      function check(condition, label) {
        if (!condition) throw Error(label);
        checked = true;
      }
      async function until(predicate, label) {
        const end = performance.now() + 4000;
        while (!predicate()) {
          if (performance.now() > end) throw Error(label + ' 超时');
          await frame();
        }
      }
      try {
        await exercise({root, id, api: PersonalDesign, check, frame, until, key});
        if (!checked) throw Error('未执行行为断言');
        passed.push(id);
      } catch (error) {
        throw Error(name + ' ' + error.message + '\n' + error.stack);
      }
    }
  }
  window.materialChecks = {test, passed};
}

export async function feedbackChecks() {
  const {test} = window.materialChecks;
  await test(41, async ({root, api, check, until}) => {
    const model = api.get(root.querySelector('[data-pds-feedback]'), 'count-up');
    const value = root.querySelector('[data-count-value]');
    model.replay();
    if (!api.reduced()) {
      check(value.textContent === '0', '重播应从零计数');
      await until(() => model.getValue() > 0, '数字递增');
    }
    model.setValue(1234, {animate:false});
    check(value.textContent === '1,234' && model.getValue() === 1234, '即时数量应停止旧动画并显示新值');
  });
  await test(42, async ({root, api, check, until}) => {
    const button = root.querySelector('.d-scr');
    const effect = api.get(root.querySelector('[data-pds-sequence]'), 'text-scramble');
    effect.cancel();
    button.click();
    if (!api.reduced()) await until(() => [...button.querySelectorAll('[data-scrambling]')].some(cell =>
      cell.firstChild.textContent !== cell.lastChild.textContent), '重播时文字发生扰动');
    effect.cancel();
    check(!effect.getPlaying() && button.textContent === button.ariaLabel && !button.querySelector('[data-scrambling]'),
      '取消后还原原文');
  });
  await test(43, async ({root, api, check}) => {
    const box = root.querySelector('[data-pds-feedback]'), content = box.querySelector('[data-skeleton-content]');
    const model = api.get(box, 'skeleton');
    model.setText('原文');
    const loading = model.load();
    check(content.inert && content.ariaHidden === 'true' && box.ariaBusy === 'true', '等待时停用正文');
    model.cancel();
    check(!(await loading) && !content.inert && content.textContent.includes('原文'), '取消恢复原文');
    model.setText('<b>新内容</b>');
    check(content.querySelector('.real-copy').textContent === '<b>新内容</b>' && !content.querySelector('b'),
      '骨架屏更新内容时应保留纯文本');
  });
  await test(46, ({root, api, check, key}) => {
    const mask = root.querySelector('.d-rev'), lines = [...mask.querySelectorAll('b')];
    key(mask, 'Enter');
    if (!api.reduced()) {
      const delays = lines.map(line => line.getAnimations()[0].effect.getTiming().delay);
      check(delays.length > 1 && delays.every((d,i) => !i || d > delays[i-1]), '逐行揭示顺序错误');
    }
    api.get(root.querySelector('[data-pds-sequence]'), 'masked-lines').cancel();
    check(lines.every(line => !line.getAnimations().length && new DOMMatrix(getComputedStyle(line).transform).isIdentity),
      '取消后每行文字应从蒙版内完整露出');
  });
  await test(48, async ({root, api, check}) => {
    const box = root.querySelector('[data-pds-feedback]').cloneNode(true);
    box.removeAttribute('id');
    root.append(box);
    try {
      let success = false;
      const task = api.create('confetti', box, {onAction: () => success});
      const particles = () => box.querySelectorAll('.d-conf > i').length;
      check(!(await task.run()) && !particles(), '取消的操作不应撒花');
      success = true;
      check(await task.run() && particles() === (api.reduced() ? 0 : 18), '提交成功后按动效设置撒花');
      task.cancel();
      check(!particles(), '取消反馈应移除彩纸');
    } finally {
      api.destroy(box);
      box.remove();
    }
  });
  await test(54, async ({root, api, check, frame}) => {
    const ring = root.querySelector('[role=progressbar]'), arc = ring.querySelector('.fg');
    const model = api.get(root.querySelector('[data-pds-feedback]'), 'progress-ring');
    model.setValue(100, {start:0});
    if (!api.reduced()) {
      const animation = arc.getAnimations()[0];
      animation.pause();
      animation.currentTime = animation.effect.getTiming().duration / 2;
      await frame();
      const offset = parseFloat(getComputedStyle(arc).strokeDashoffset);
      const progress = Math.round(100 * (1 - offset / parseFloat(getComputedStyle(arc).strokeDasharray)));
      check(progress > 0 && progress < 100 && ring.ariaValueNow === String(progress) &&
        ring.querySelector('b').textContent === progress + '%', '圆弧、数字和读屏值不同步');
    }
    model.setValue(100, {animate:false});
    check(ring.ariaValueNow === '100' && !parseFloat(getComputedStyle(arc).strokeDashoffset), '环形进度没有填满');
  });
  await test(73, ({root, api, check}) => {
    const host = root.querySelector('[data-pds-sequence]'), button = host.querySelector('.tw');
    const effect = api.get(host, 'typewriter');
    button.click();
    if (!api.reduced()) {
      const typing = button.getAnimations().find(a => a.effect.getKeyframes().some(k => k.width));
      check(typing && effect.getPlaying(), '重播未逐字展开');
      typing.pause();
      typing.currentTime = typing.effect.getTiming().duration / 2;
      check(button.textContent === host.dataset.text && button.scrollWidth <= button.clientWidth + 1,
        '全文出现时文字宽 ' + button.scrollWidth + 'px，可见宽 ' + button.clientWidth + 'px');
    }
    effect.cancel();
    check(!effect.getPlaying() && button.textContent === button.ariaLabel && button.scrollWidth <= button.clientWidth + 1,
      '停止后应显示完整文字并保留可访问名称');
  });
}
