export async function scrollChecks() {
  const {test} = window.materialChecks;
  const rect = el => el.getBoundingClientRect();
  const end = view => view.scrollTo({top: view.scrollHeight, behavior: 'instant'});
  const settle = el => Promise.all(el.getAnimations().filter(a => a instanceof CSSTransition).map(a => a.finished));

  // Check text growth in the exported grids, independent of the gallery's example data.
  await test([12, 15], ({root, id, check}) => {
    const host = document.createElement('section');
    host.style.cssText = 'position:fixed;inset:0 auto auto 0;pointer-events:none;width:' + root.clientWidth + 'px';
    host.innerHTML = JSON.parse(document.querySelector('#lab-data').textContent).adoptionFragments[root.dataset.material];
    document.body.append(host);
    try {
      const grid = host.querySelector('.d-bento,.d-mas'), cards = [...grid.children];
      const height = grid.offsetHeight, last = cards.at(-1), summary = document.createElement('p');
      // Explicit lines must outgrow the original grid even when no words wrap.
      const excerpt = [
        '《城市里的河流》作者访谈，', '附沿岸步行路线和街区照片。',
        '作者沿着旧河道走了三年，', '从码头边的早市一路走到城南的铁路桥，', '记录下两岸街巷的变化。',
        '访谈结束后，读者可以跟随作者重走书中的一段路，', '带上老照片，看看当年的渡口如今在哪里。'
      ];
      summary.style.whiteSpace = 'pre-line';
      last.append(summary);
      const lineHeight = parseFloat(getComputedStyle(summary).lineHeight);
      const copies = Math.floor(height / (lineHeight * excerpt.length)) + 1;
      summary.textContent = (excerpt.join('\n') + '\n').repeat(copies);
      check(grid.offsetHeight > height,
        `长文本未撑开网格 ${height}→${grid.offsetHeight}px，段落 ${summary.offsetHeight}px，行高 ${lineHeight}px`);
      cards.forEach((card, i) => {
        const parts = card.getClientRects().length;
        check(parts === 1, `第 ${i + 1} 张卡片分成了 ${parts} 块`);
        check(rect(card).bottom <= rect(grid).bottom + 1,
          `第 ${i + 1} 张卡片下沿 ${rect(card).bottom} 超出网格下沿 ${rect(grid).bottom}`);
      });
      const text = document.createRange(), box = rect(last);
      text.selectNodeContents(summary);
      const lines = [...text.getClientRects()].filter(r => r.width > 0);
      check(summary.checkVisibility({visibilityProperty:true, opacityProperty:true}) && lines.length >= copies * excerpt.length,
        `段落未完整显示，预期至少 ${copies * excerpt.length} 行，实测 ${lines.length} 个文字片段`);
      const outside = lines.find(r => r.left < box.left - 1 || r.right > box.right + 1 || r.top < box.top - 1 || r.bottom > box.bottom + 1);
      check(!outside, `文字越出末卡，文字 ${JSON.stringify(outside)}，末卡 ${JSON.stringify(box)}`);
      check(summary.scrollHeight <= summary.clientHeight + 1,
        `段落内容高 ${summary.scrollHeight}px，显示高度 ${summary.clientHeight}px`);
      if (id === 12) check(cards[0].offsetWidth > cards[1].offsetWidth,
        `主卡宽 ${cards[0].offsetWidth}px，分项宽 ${cards[1].offsetWidth}px`);
      else check(cards.some(el => el.offsetLeft !== cards[0].offsetLeft),
        `瀑布流未分栏，所有卡片左边距均为 ${cards[0].offsetLeft}px`);
    } finally { host.remove(); }
  });
  await test(13, async ({root, check, frame}) => {
    const toggle = root.querySelector('[data-grid-toggle]'), [a, b] = root.querySelector('.blocks').children;
    toggle.click();
    await frame();
    const line = root.querySelector('.gv');
    await settle(line);
    check(getComputedStyle(line).opacity === '1' && rect(a).right < rect(line).left && rect(line).right < rect(b).left,
      '显示的网格线未落在栏间');
    toggle.click();
    await settle(line);
    check(getComputedStyle(line).opacity === '0', '网格线未收起');
  });
  await test(14, async ({root, check, until}) => {
    const view = root.querySelector('[data-pds-scroll-story]'), last = view.querySelector('.pds-story-steps').lastElementChild;
    end(view);
    await until(() => view.querySelector('[aria-current=step]') === last, '滚动切换到末章');
    check(view.scrollTop > 0 &&
      view.querySelector('.pds-story-marker').textContent === last.dataset.marker, '滚到底部后章节与标记未同步');
  });
  await test(16, ({root, api, check, key}) => {
    const view = root.querySelector('[data-pds-continuous]'), track = view.querySelector('.pds-loop-track');
    view.focus({preventScroll:true});
    const state = () => track.getAnimations()[0]?.playState;
    if (api.reduced()) return check(!state() && !track.querySelector('[data-loop-copy]').offsetWidth, '减少动效时仍滚动或重读');
    check(state() === 'paused', '聚焦时未暂停滚动');
    key(view, ' ');
    check(state() === 'running' && track.lastElementChild.inert, '空格未恢复滚动或副本可交互');
    view.blur();
  });
  await test(17, async ({root, api, check, key, until}) => {
    const track = root.querySelector('.pds-carousel-track'), next = root.querySelector('[data-carousel-next]');
    const carousel = api.get(root.querySelector('[data-pds-carousel]'), 'carousel');
    check(root.querySelector('[data-carousel-prev]').disabled && !next.disabled, '轮播起点按钮错误');
    key(track, 'End');
    await until(() => next.disabled, '键盘移到轮播末页');
    check(track.scrollLeft > 0 && carousel.getValue() === track.lastElementChild.dataset.value && !carousel.next(),
      '末页与选中项不符或仍可越界');
  });
  await test([19, 20], async ({root, id, check, until}) => {
    const view = root.querySelector('[data-pds-scroll-header]'), heading = view.querySelector('.pds-scroll-heading');
    const height = heading.offsetHeight, flag = id === 19 ? 'shrink' : 'hidden';
    const changed = () => id === 19 ? heading.offsetHeight < height : rect(heading).bottom <= rect(view).top + 1;
    view.scrollTop = (view.scrollHeight - view.clientHeight) / 2;
    await until(() => view.dataset[flag] === 'true', '标题响应滚动');
    await settle(heading);
    check(changed(), '向下滚动未收缩或隐藏标题');
    view.scrollTop = 0;
    await until(() => view.dataset[flag] === 'false', '标题响应回顶');
    await settle(heading);
    check(!changed(), '回到顶部未恢复标题');
  });
  await test(45, async ({root, check, until}) => {
    const bar = root.querySelector('[role=progressbar]');
    check(bar.ariaValueNow === '0' && !rect(bar.firstElementChild).width, '进度条起点未清零');
    end(root.querySelector('.pds-progress-viewport'));
    await until(() => bar.ariaValueNow === '100', '滚动到进度终点');
    check(rect(bar.firstElementChild).width === rect(bar).width, '滚到底后进度未填满');
  });
  await test(49, async ({root, api, check, until}) => {
    const view = root.querySelector('[data-pds-scroll-reveal]'), last = view.querySelector('.pds-reveal-items').lastElementChild;
    const opacity = () => +getComputedStyle(last).opacity;
    const initial = opacity();
    end(view);
    await until(() => opacity() === 1, '末行完整显现');
    check(view.scrollTop > 0 && (api.reduced() || initial < 1), '滚动后末行没有随进度显现');
  });
  await test(51, async ({root, check, key, until}) => {
    const stack = root.querySelector('[data-pds-stack]'), top = stack.lastElementChild, next = top.previousElementSibling;
    top.focus({preventScroll:true});
    key(top, 'ArrowRight');
    await until(() => stack.firstElementChild === top, '顶层卡片移到底层');
    check(top.inert && !next.inert && document.activeElement === next, '交互与焦点未交给新顶层');
  });
  await test(57, ({root, check}) => {
    const target = root.querySelector('.pds-like-target');
    target.click();
    check(target.ariaPressed === 'false', '单击误点赞');
    target.dispatchEvent(new MouseEvent('dblclick', {bubbles:true}));
    check(target.ariaPressed === 'true' && root.querySelector('[data-demo-status]').textContent, '双击点赞未回传结果');
  });
  await test(61, async ({root, check, until}) => {
    const feed = root.querySelector('[data-pds-infinite]'), list = feed.querySelector('[role=list]');
    const count = list.children.length, cursor = feed.dataset.cursor;
    end(feed);
    await until(() => list.children.length > count, '滚动加载下一页');
    const values = [...list.children].map(el => el.dataset.value);
    check(feed.dataset.cursor !== cursor && new Set(values).size === values.length && feed.ariaBusy === 'false',
      '加载后游标未推进、条目重复或仍在等待');
  });
  await test(69, ({root, check}) => {
    const input = root.querySelector('input'), line = root.querySelector('.pds-compare-line');
    const before = root.querySelector('.pds-compare-before'), clip = () => getComputedStyle(before).clipPath;
    const initial = clip(), x = rect(line).left;
    input.value = '25';
    input.dispatchEvent(new Event('input', {bubbles:true}));
    check(rect(line).left < x && clip() !== initial, '拖动对比滑杆未同步移动分界线与图片裁切');
  });

  // U14. Keep the real stage and own the two requests so both completion and a late reply are deterministic.
  await test(70, async ({root, api, check, frame}) => {
    const view = root.querySelector('[data-pds-refresh]').cloneNode(true);
    view.removeAttribute('id');
    const content = view.querySelector('.pds-refresh-content'), spinner = view.querySelector('.pds-refresh-spinner');
    const requests = [], results = [];
    view.addEventListener('pds:action', e => {
      e.stopPropagation();
      e.detail.respondWith(new Promise(resolve => requests.push({signal:e.detail.signal, resolve})));
    });
    view.addEventListener('pds:refresh', e => results.push(e.detail.result));
    const pointer = (type, clientY) => view.dispatchEvent(new PointerEvent('pointer' + type,
      {pointerId:1, pointerType:'mouse', clientY, bubbles:true}));
    const pull = () => { pointer('down', 10); pointer('move', 100); };
    root.querySelector('.stage').append(view);
    try {
      api.mount(view);
      const home = rect(content).top;
      pull();
      check(rect(content).top > home, '下拉未带动内容');
      pointer('cancel', 100);
      await settle(content);
      check(!requests.length && rect(content).top === home, '取消拖动后未回位或误刷新');
      pull();
      const held = rect(content).top;
      pointer('up', 100);
      pull();
      pointer('up', 100);
      await frame();
      await settle(spinner);
      const report = api.checkGeometry(view, ['U14']);
      check(view.ariaBusy === 'true' && requests.length === 1 && rect(content).top === held &&
        rect(spinner).bottom > home && report.checked && !report.pending.length && !report.issues.length,
        'U14 等待期间重复请求、列表回缩或刷新图标覆盖正文');
      requests[0].resolve('已刷新');
      await frame();
      await settle(content);
      check(view.ariaBusy === 'false' && rect(content).top === home && results[0] === '已刷新', '刷新完成未回位');
      const pending = api.get(view,'refresh').refresh();
      api.destroy(view);
      check(await Promise.race([pending,frame()]) === false, '销毁后仍在等待刷新结果');
      requests[1].resolve('迟到');
      await frame();
      check(requests[1].signal.aborted && results.length === 1 && view.ariaBusy === 'false', '退出未中止刷新或接受了迟到结果');
    } finally {
      api.destroy(view);
      view.remove();
    }
  });
  await test(71, async ({root, api, check, frame}) => {
    const view = root.querySelector('[data-pds-parallax]'), range = api.get(view, 'parallax').getRange();
    const shift = layer => new DOMMatrixReadOnly(getComputedStyle(view.querySelector('.pds-parallax-' + layer)).transform).m42;
    for (const top of [0, range / 2, range]) {
      view.scrollTop = top;
      await frame();
      const report = api.checkGeometry(view, ['U15']);
      check(report.checked && !report.issues.length, 'U15 视差背景没有覆盖滚动区');
    }
    check(view.scrollTop > 0 && (api.reduced() ? !shift('bg') : shift('bg') > 0 && shift('mid') > shift('bg')),
      '滚动后背景与中景未分层移动');
  });
  await test(72, async ({root, check, frame}) => {
    const view = root.querySelector('[data-pds-sticky]'), button = view.querySelector('[data-sticky-action]');
    const top = rect(button).top;
    end(view);
    await frame();
    check(view.scrollTop > 0 && Math.abs(rect(button).top - top) <= 1, '操作条未固定在滚动区底部');
    button.click();
    await frame();
    check(!button.disabled && root.querySelector('[data-demo-status]').textContent.includes(button.textContent),
      '吸底按钮未执行所选动作或未恢复');
  });
}
