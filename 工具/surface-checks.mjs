export async function surfaceChecks() {
  const { test } = window.materialChecks;
  const finish = root => {
    const transitions = root.getAnimations({subtree:true}).filter(a => a instanceof CSSTransition);
    for (const a of transitions) a.finish();
    return transitions.length;
  };
  const matrix = (el, pseudo) => new DOMMatrixReadOnly(getComputedStyle(el, pseudo).transform);
  const pointer = (el, type, x, y) =>
    el.dispatchEvent(new PointerEvent(type, {pointerType:'mouse', clientX:x, clientY:y}));

  await test(47, ({root, check}) => {
    const link = root.querySelector('.d-link a');
    link.focus({preventScroll:true, focusVisible:true});
    check(finish(link), '聚焦应触发扫线过渡');
    const line = getComputedStyle(link, '::after');
    check(parseFloat(line.transformOrigin) === 0 && matrix(link, '::after').a === 1, '聚焦时扫线从左展开');
    link.blur();
    finish(root);
    check(parseFloat(line.transformOrigin) > 0 && matrix(link, '::after').a === 0, '失焦后向右收线');
  });

  await test(22, ({root, check}) => {
    const target = root.querySelector('[data-material-target]');
    const lift = () => [...target.querySelectorAll('.s')].map(el => -matrix(el).f);
    target.focus({preventScroll:true});
    finish(root);
    const [back, middle, front] = lift();
    check(back === 0 && middle > back && front > middle, '聚焦后前层比中层抬得更高');
    target.blur();
    finish(root);
    check(lift().every(y => y === 0), '失焦后各层复位');
  });

  await test([23,24,25,26,31], ({root, id, check}) => {
    const button = root.querySelector('[data-material-toggle]');
    const face = root.querySelector('.box,.b,.p,.d-grain,.pad');
    const style = getComputedStyle(face, id === 26 ? '::after' : null);
    const active = () => {
      if (id === 24) return style.boxShadow.replace(/\([^)]*\)/g, '').includes(',');
      if (id === 25) return style.backdropFilter.includes('blur');
      if (id === 26) return Number(style.opacity) > 0 && style.pointerEvents === 'none';
      return style.boxShadow.includes('inset');
    };
    const initial = active();
    for (const expected of [!initial, initial]) {
      let event;
      root.addEventListener('pds:material', e => { event = e.detail; }, {once:true});
      button.click();
      finish(root);
      check(active() === expected && button.getAttribute('aria-pressed') === String(expected) &&
        event?.active === expected && event.value === button.dataset.value, '材质变化应与按下状态、事件值一致');
    }
  });

  await test([27,28,32,33], async ({root, id, api, check, frame}) => {
    const host = root.querySelector('[data-pds-material]');
    const control = api.get(host, 'material-surfaces');
    control.setPaused(true);
    await frame();
    const loops = host.getAnimations({subtree:true}).filter(a => a.effect.getTiming().iterations === Infinity);
    check(loops.length === (id === 27 ? 3 : 1) && loops.every(a => a.playState === 'paused'), '循环能暂停');
    for (const a of loops) {
      const style = getComputedStyle(a.effect.target, a.effect.pseudoElement);
      const read = () => id === 28 ? style.backgroundImage : id === 32 ? style.backgroundPosition : style.transform;
      a.currentTime = 0;
      const start = read();
      a.currentTime = a.effect.getTiming().duration / 2;
      check(read() !== start, '循环中段应改变实际画面');
    }
    control.setPaused(false);
    await frame();
    check(loops.every(a => a.playState === 'running'), '循环能恢复播放');
  });

  await test([29,30,40], async ({root, id, check, frame}) => {
    const area = root.querySelector('.d-spot .c,.d-tilt,.d-mag');
    const card = root.querySelector('.c,.m');
    const r = (id === 40 ? card : area).getBoundingClientRect();
    pointer(area, 'pointermove', r.x + r.width * .75, r.y + r.height * .25);
    await frame();
    finish(root);
    const spot = getComputedStyle(card, '::before');
    if (id === 29) check(parseFloat(spot.left) > r.width / 2 && parseFloat(spot.top) < r.height / 2, '光斑跟随指针到右上方');
    else if (id === 30) check(!matrix(card).is2D, '偏离中心时产生三维倾斜');
    else check(matrix(card).e > 0 && matrix(card).f < 0, '按钮向指针移动');
    pointer(area, 'pointercancel');
    finish(root);
    check(id === 29 ? Math.abs(parseFloat(spot.left) - r.width / 2) < 1 &&
      Math.abs(parseFloat(spot.top) - r.height / 2) < 1 : matrix(card).isIdentity, '指针取消后复位');
  });

  await test([34,50,68], ({root, id, key, check}) => {
    const target = root.querySelector('[data-material-target]');
    const faces = [...target.querySelectorAll('[data-material-face]')];
    const visible = open => target.getAttribute('aria-expanded') === String(open) &&
      faces.every(el => el.inert === ((el.dataset.materialFace === 'before') === open));
    const revealed = () => id === 34 ? !getComputedStyle(target.querySelector('.rev')).clipPath.includes('100%') :
      id === 50 ? matrix(target).a < 0 : matrix(target.querySelector('i,img')).a > 1;
    target.focus({preventScroll:true});
    key(target, 'Enter');
    target.blur();
    finish(root);
    check(visible(true) && revealed(), '回车固定后保持展开，仅显示面可交互');
    target.focus({preventScroll:true});
    key(target, 'Escape');
    finish(root);
    check(visible(false) && !revealed(), 'Esc 恢复初始内容');
    target.blur();
  });

  await test(35, ({root, check}) => {
    const area = root.querySelector('.stage'), dot = area.querySelector('.cur'), r = area.getBoundingClientRect();
    pointer(area, 'pointerenter', r.x + r.width / 2, r.y + r.height / 2);
    const size = dot.offsetWidth;
    pointer(area, 'pointerdown', r.x + r.width / 2, r.y + r.height / 2);
    finish(area);
    check(getComputedStyle(dot).visibility === 'visible' && dot.offsetWidth < size, '按下缩小光标');
    pointer(area, 'pointercancel');
    finish(area);
    check(getComputedStyle(dot).visibility === 'hidden' && dot.offsetWidth === size, '取消后隐藏并还原光标');
  });

  await test([36,37,38], ({root, id, api, check}) => {
    const host = root.querySelector('[data-pds-sequence]');
    const control = api.get(host, host.dataset.pdsSequence);
    host.querySelector('[data-sequence-replay]').click();
    const motions = host.querySelector('.stage').getAnimations({subtree:true});
    const seek = fraction => motions.forEach(a => { a.currentTime = a.effect.getTiming().duration * fraction; });
    if (id === 36) {
      seek(.25);
      const balls = [...host.querySelectorAll('.ball')];
      check(new Set(balls.map(b => b.offsetLeft)).size > 1, '同一进度下缓动轨迹有别');
    } else if (id === 37) {
      seek(.65);
      check(matrix(host.querySelector('.ball')).f > 0, '回弹经过静止位置');
    } else {
      const delays = motions.map(a => a.effect.getTiming().delay);
      check(delays.at(-1) > delays[0] && delays.every((d,i) => !i || d >= delays[i-1]), '按顺序交错入场');
    }
    control.cancel();
    check(control.getState() === 'settled' && !host.querySelector('.stage').getAnimations({subtree:true}).length,
      '取消后直接落到终态');
  });

  await test(39, ({root, key, check}) => {
    const thumb = root.querySelector('[data-share]'), close = root.querySelector('.close-shared');
    const detail = root.querySelector('.detail'), width = thumb.offsetWidth;
    thumb.click();
    finish(root);
    check(thumb.offsetWidth > width && !detail.inert && document.activeElement === close, '原图展开，焦点进入详情');
    key(close, 'Escape');
    check(detail.inert && close.inert && document.activeElement === thumb, '关闭后详情退出交互，焦点返回缩略图');
  });

  await test(44, ({root, api, check}) => {
    const host = root.querySelector('[data-pds-sequence]'), button = host.querySelector('button');
    const r = button.getBoundingClientRect();
    let value;
    host.addEventListener('pds:activate', e => { value = e.detail.value; }, {once:true});
    button.dispatchEvent(new MouseEvent('click', {detail:1, clientX:r.x + r.width / 4, clientY:r.y + r.height / 2}));
    const wave = button.querySelector('.rp');
    check(wave && Math.abs(wave.offsetLeft + wave.offsetWidth / 2 - r.width / 4) < 2 && value === host.dataset.value,
      '波纹从实际触点出发，回传业务值');
    api.get(host, 'ripple-button').cancel();
    check(!button.querySelector('.rp'), '取消清除波纹');
  });
}
