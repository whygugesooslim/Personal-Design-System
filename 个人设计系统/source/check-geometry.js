/* Local preview helper. Load after the project's own runtime. */
export function installGeometry(PersonalDesign) {
  const { get, reduced } = PersonalDesign;
  /* check-geometry:start */
  function checkGeometry(root = document, cases = null) {
    const filter = cases == null ? null : new Set(typeof cases === 'string' ? [cases] : cases);
    const wanted = id => !filter || filter.has(id);
    const forced = matchMedia('(forced-colors: active)').matches;
    const settled = el => !el.getAnimations().some(a => a.playState === 'running');
    // 用浏览器自身的颜色解析器统一项目色板中的 #rgb、#rrggbb、rgb() 和 hsl()，不挂入页面。
    let parser;
    const colorMatches = (actual, expected) => {
      parser ??= document.createElement('span').style;
      parser.color = '';
      parser.color = expected === 'transparent' ? 'rgba(0, 0, 0, 0)' : expected;
      return actual === parser.color;
    };
    const issues = [],
      warnings = [],
      pending = [],
      matched = new Set(),
      profiles = CSS.supports('corner-shape:superellipse(1.375)');
    const near = (a, b) => Math.abs(a - b) < 0.08;
    // CSS zoom affects viewport rectangles, not project tokens or computed CSS lengths.
    // Only normalize measurements compared within a control. Hit testing stays in viewport pixels.
    const zoomOf = (el, style) => el.currentCSSZoom || parseFloat(style.getPropertyValue('--pds-fit-zoom')) || 1;
    const localRect = (el, zoom) => {
      const r = el.getBoundingClientRect();
      return zoom === 1 ? r : new DOMRect(r.x / zoom, r.y / zoom, r.width / zoom, r.height / zoom);
    };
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
    /* pds:group controls */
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
        zoom = zoomOf(el, style),
        box = localRect(el, zoom);
      const track = el.matches('.pds-switch-track'),
        picker = !!el.closest('[data-pds-theme-picker]');
      const base = getComputedStyle(scope),
        token = key => base.getPropertyValue('--pds-' + key).trim();
      // 旧项目没有这两个用途，原来的浅色模式均使用白底。
      const fill = key => token(key) || (scope.dataset.pdsTheme === 'dark' ? '' : '#fff');
      const height = token('button-height');
      if (wanted(kind)) matched.add(kind);
      if (wanted('U32') && !track && !el.matches('input[type=search]')) matched.add('U32');
      checked++;
      if (el.matches('input[type=search]')) {
        fail('搜索须复用完整的项目搜索框');
        continue;
      }
      const concentric = (other, gap) =>
        style.cornerShape === other.cornerShape &&
        radius.every(key => {
          const prop = 'border' + key + 'Radius';
          return near(parseFloat(style[prop]) - parseFloat(other[prop]), gap);
        });
      if (el.matches('.pds-field')) {
        // The trailing margin subtracts 1px. Fractional zoom snaps that border to viewport
        // pixels, or to device pixels in WebKit where the computed width stays at 1px.
        const borderLoss = value => {
          const width = parseFloat(value);
          if (zoom <= 1) return 0;
          if (width === 1) {
            const physical = zoom * devicePixelRatio;
            return 1 - Math.floor(physical) / physical;
          }
          return near(width * zoom, Math.floor(zoom)) ? 1 - width : 0;
        };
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
            const input = getComputedStyle(search);
            if (!colorMatches(style.backgroundColor, fill('search-fill')) ||
                style.backgroundImage !== 'none' || input.backgroundImage !== 'none' ||
                (input.backgroundColor !== 'rgba(0, 0, 0, 0)' && input.backgroundColor !== style.backgroundColor))
              fail('搜索框与输入区在聚焦前后都应使用当前模式的 search-fill');
            if (
              !el.matches(':focus-within,:hover') &&
              settled(el) &&
              ((parseFloat(style.borderTopWidth) < 1 && !borderLoss(style.borderTopWidth)) ||
                !colorMatches(style.borderTopColor, token('search-line')))
            )
              fail('搜索框静息边线应使用 search-line');
          }
          if (visible !== (!!search.value && !search.matches(':disabled,[readonly]')))
            fail('清空按钮应随搜索内容显隐');
        }
        if (visible) {
          checked++;
          const r = localRect(button, zoom),
            gap = px(token('selection-inset'));
          if (
            ![
              r.top - box.top,
              box.bottom - r.bottom,
              (style.direction === 'rtl' ? r.left - box.left : box.right - r.right) + borderLoss(style.borderInlineEndWidth)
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
        const hit = label && localRect(label, zoom);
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
        rect = localRect(face, zoom),
        gap = rect.top - box.top;
      if (gap <= 0 || !near(gap, box.bottom - rect.bottom)) fail('上下留白不等或底板越界');
      if (track || picker) {
        if (
          !rounded(style, track && zoom > 1 ? px(token('switch-height')) : box.height) ||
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
          (!colorMatches(inner.backgroundColor, fill('segment-fill')) ||
            inner.boxShadow.includes('inset') ||
            inner.outlineStyle !== 'none' ||
            ['Top', 'Right', 'Bottom', 'Left'].some(side => parseFloat(inner['border' + side + 'Width']) > 0))
        )
          fail('分段底板使用当前模式的 segment-fill，无描边，仅强制配色时增强选中标记');
        const rail = surface(el),
          indicator = surface(face);
        const layers = [contrast(surface(el.parentElement), rail), contrast(rail, indicator)];
        if (!forced && layers.some(r => r != null && r < 1.15))
          fail('分段控件的背景、轨道、底板层次太近，邻层明暗比应至少为 1.15');
        if (!forced && layers.includes(null)) pending.push(name + '（复杂底色需目检）');
        for (const option of el.querySelectorAll(':scope>button:not(:disabled,[aria-disabled=true])')) {
          const ratio = contrast(
            luminance(getComputedStyle(option).color),
            option.getAttribute('aria-checked') === 'true' ? indicator : rail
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
      const target = localRect(active, zoom),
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
    /* pds:group observers */
    const visible = el =>
      el?.getClientRects().length && el.checkVisibility?.({ visibilityProperty: true }) !== false;
    const rect = el => el.getBoundingClientRect();
    const labelOf = el => el.id || el.getAttribute('aria-label') || el.closest('[id]')?.id || el.localName;
    const changing = el => el.getAnimations().some(a =>
      a.playState === 'running' && a.effect?.getTiming().iterations !== Infinity);
    function observe(id, selector, test, results = issues) {
      if (!wanted(id)) return;
      for (const el of matches(root, selector)) {
        if (!visible(el) || !el.closest('.pds')) continue;
        const name = labelOf(el);
        if (changing(el)) {
          if (results === issues) pending.push(name);
          continue;
        }
        const reason = test(el, rect(el), getComputedStyle(el));
        matched.add(id);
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
      const mixed = el.ownerSVGElement.previousElementSibling?.matches('input:indeterminate');
      const uneven = mixed
        ? p.width <= 0 || p.height > 0.1 || Math.abs(gaps[0] - gaps[2]) > 0.1 || Math.abs(gaps[1] - gaps[3]) > 0.1
        : Math.max(...gaps) - Math.min(...gaps) > 0.1;
      if (uneven || Math.min(...gaps) <= 0 || s.strokeLinecap !== 'round')
        return mixed ? '半选横杠应水平居中、两端为圆头并与边框留有间距' : '勾线描边后的四边留白不一致或缺少圆头';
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
      if (lines.length !== 1 || !visible(lines[0])) return '横向标签页（18）应共用一条可见的指示线';
      const line = lines[0];
      if (!settled(line)) {
        pending.push(labelOf(group));
        return;
      }
      for (const tab of tabs) {
        if (tab.matches('[data-pds-sweep],.lk') || tab.querySelector('[data-pds-sweep],.lk'))
          return '横向标签已有指示线，请移除各自的下划线扫过（47）';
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
        return '指示线缺少平移过渡，请实测标签页（18）的正向与反向切换';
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
        const zoom = zoomOf(el, s), i = localRect(icon, zoom), box = localRect(el, zoom),
          end = s.direction === 'rtl' ? i.left - box.left : box.right - i.right,
          pad = px(s.getPropertyValue('--pds-field-pad-x').trim()) || parseFloat(s.paddingInlineStart);
        if (
          !i.width || !i.height || Math.abs(i.top + i.bottom - (box.top + box.bottom)) > 2 ||
          !pad || (native || arrow.position === 'absolute'
            ? Math.abs(end - pad) > 1.1 || parseFloat(s.paddingInlineEnd) < i.width + 2 * pad - 1
            : end < pad - 1)
        )
          return '下拉箭头未按字段内缩居中，或文字占用了箭头空间';
        if (native) {
          const menu = shell.querySelector(':scope > [data-anchor-panel][role=listbox]');
          if (!menu || !shell.matches('[data-pds-anchor=dropdown]') || el.getAttribute('aria-controls') !== menu.id)
            return '单选只有收起样式，未挂载下拉菜单（08）';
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
        if (el.matches('.pds-table tbody tr[data-id] .lk')) return;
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
          return '文字操作缺少下划线扫过（47），图文混排时只标记文字';
        const trigger = el.closest('button,a,[role=button]');
        if (
          trigger?.matches(
            ':is(:hover,:focus-visible):not(:disabled,[aria-disabled=true],[aria-busy=true])'
          ) &&
          (!Number(line.opacity) ||
            (line.transform !== 'none' && new DOMMatrixReadOnly(line.transform).a < 0.98))
        )
          return '悬停或聚焦后下划线扫过（47）未展开';
        if (!reduced() && !line.transitionDuration.split(',').some(t => parseFloat(t) > 0))
          return '扫线缺少过渡，请核对悬停和键盘聚焦';
      }
    );
    observe('U36', '[data-step-next],[data-step-previous]', (el, r) => {
      const face = el.closest('[data-pds-feedback=stepper]')?.querySelector('.pds-feedback');
      if (face && visible(face) && r.top < rect(face).bottom - 1) return '步骤操作与步骤展示区发生重叠';
    });
    observe('U39', '[data-pds-sidebar]', (el, r, s) => {
      if (s.display === 'contents' || s.getPropertyValue('--pds-splitter-display').trim() === 'none') return;
      const edge = el.querySelector(':scope>.pds-splitter');
      if (!visible(edge) || getComputedStyle(edge).pointerEvents === 'none' || rect(edge).width < 6)
        return '常驻侧栏没有可操作的拖动边界';
      if (edge.textContent.trim() || edge.title) return '侧栏边界存在可见拖动提示';
      const right = el.dataset.pdsSide === 'right';
      const boundary = right ? r.left : r.right;
      if (rect(edge).left > boundary + 1 || rect(edge).right < boundary - 1)
        return '调宽边界应靠近主体';
      if (el.parentElement.matches('.pds-columns')) {
        const fixed = s.maxWidth.endsWith('px') && s.minWidth.endsWith('px')
          ? parseFloat(s.maxWidth) <= parseFloat(s.minWidth)
          : edge.ariaValueMax != null && Number(edge.ariaValueMax) <= Number(edge.ariaValueMin);
        if (fixed) return '侧栏没有可调宽度，请将低频区域移到下方或收起';
      }
    });
    observe('U39', '.pds-columns>main', (el, r) => {
      if (r.width + 1 < Math.min(360,el.parentElement.clientWidth))
        return '三栏主区过窄，请将右栏移到下方或收起';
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
    const modal = ['U41','U49','U50','U51'].some(wanted) && document.querySelector('dialog[open]:modal');
    if (wanted('U41')) {
      const mono = /黑白|单色|灰度|灰阶|\b(mono(chrome)?|gr[ae]yscale|black[- ]and[- ]white|b&w)\b/i;
      // Check media and their ancestors only. A drawing need not have an ARIA role or inline fills.
      for (const el of matches(root, 'img,svg,figure,[role=img],.hero,.cover,.illustration')) {
        const image = el.localName === 'img', svg = el.localName === 'svg';
        const broken = image && el.complete && !el.naturalWidth && el.matches('[class*=cover],[class*=hero],[fetchpriority=high]');
        if (!broken) {
          if (forced || (modal && !modal.contains(el)) || (image && !el.naturalWidth) ||
              el.closest(':disabled,[aria-disabled=true],[inert],[aria-busy=true],.icon,.pds-icon,[class$="-icon"],[data-icon],.pds-checkmark') ||
              el.matches(':hover,:active,:focus-visible') || el.closest('a:hover')) continue;
          if (svg && (el.ownerSVGElement || el.closest('button,[role=button]') || el.matches('[fill=currentColor i],[stroke=currentColor i]') ||
              el.querySelector(':scope>use,[fill=currentColor i],[stroke=currentColor i]'))) continue;
          if (!image && !svg && !/url\(|image-set\(/.test(getComputedStyle(el).backgroundImage)) continue;
        }
        const scope = el.closest('.pds[data-pds-project]') || el.closest('.pds');
        if (!scope || !visible(el)) continue;
        const name = labelOf(el);
        if (broken) {
          issues.push({id:'U41',control:name,reason:'主图加载失败'});
        } else {
          const r = rect(el);
          if (!r.width || !r.height || r.right <= 0 || r.left >= innerWidth || r.bottom <= 0 || r.top >= innerHeight ||
              el.checkVisibility?.({opacityProperty:true}) === false) continue;
          let source, moving = false, intentional = false;
          for (let node = el; node; node = node.parentElement) {
            const caption = node.matches('figure,svg') && node.querySelector(':scope>figcaption,:scope>title')?.textContent;
            if (node.matches('.mono,.monochrome,.black-and-white') ||
                mono.test([node.alt,node.getAttribute('aria-label'),node.title,caption].join(' '))) {
              intentional = true;
              break;
            }
            moving ||= changing(node);
            const style = getComputedStyle(node);
            if (style.display !== 'contents' && /\b(?:grayscale\((?:1|100%)?\)|saturate\(0%?\))/.test(style.filter))
              source = node;
            if (node === scope) break;
          }
          if (intentional) continue;
          if (moving) { pending.push(name); continue; }
          if (source) warnings.push({id:'U41',control:name,
            reason:'内容图被' + (source === el ? '自身' : '上层容器') + '的滤镜完全去色，请核对是否符合原作意图'});
        }
        matched.add('U41');
        checked++;
      }
    }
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
        return '倒计时线与提示底色难以分辨，请在浅色和深色下复查';
      if (!bar.getAnimations().some(a => a.playState === 'running' || a.playState === 'finished'))
        return '倒计时线未随提示剩余时间变化';
    });
    observe('U46', '[data-pds-reorder]', list => {
      const row = document.activeElement;
      if (row?.parentElement !== list || !row.matches('.pds-reorder-item')) return;
      if (!settled(row)) pending.push(labelOf(row));
      else if (exposure(row).state !== 'full')
        return '焦点行可能被裁切或遮挡。连续按 Alt 加上下键，在换位后核对当前项。';
    }, warnings);
    observe('U47', '.pds-table td.number', (el, r) => {
      if (el.childElementCount || !/^\S+$/.test(el.textContent.trim())) return;
      const range = document.createRange();
      range.selectNodeContents(el);
      const lines = [...range.getClientRects()].filter(box => box.width);
      if (lines.some(box => box.top > lines[0].top + 2 || box.right > r.right + 1))
        return '表格编号断行或越界，请保留完整的单行编号';
    });
    // 下面的比例只筛出值得复看的画面，不参与排版，也不计入 issues。
    /* pds:group advice */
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
    const collections = 'tbody,ul,ol,[role=list],[role=grid],.list,.grid,.results,.cards,[class$="-list"],[class$="-grid"]';
    const records = 'li,tr,article,[role=row],[role=listitem],a,button,.card,.row,[class$="-card"],[class$="-row"]';
    const quietSpace = '.pds-reading,[data-pds-photo-grid],.pds-empty-state,[aria-busy=true]';
    function crowded(area) {
      if (area.closest(quietSpace)) return;
      const clipped = n => n.clientWidth && n.scrollWidth > n.clientWidth + 2 && visible(n) &&
        !n.closest('nav,[data-pds-title-list],' + quietSpace) && rect(n).top < innerHeight && rect(n).bottom > 0;
      // A long list may scroll at any width. Only horizontal pressure implicates the sidebar.
      if ((clipped(area) && ![...area.querySelectorAll(quietSpace)].some(visible)) ||
          [...area.querySelectorAll('.pds-table-wrap,[role=grid],[role=toolbar],.pds-task-tools')].some(clipped))
        return '主区内容超出可用宽度';
      if ([...area.querySelectorAll('th,td,.pds-title,.title,button,h2,h3')].some(n =>
        clipped(n) && getComputedStyle(n).textOverflow === 'ellipsis')) return '主区有文字被截断';
    }
    advise('U49', 'aside,[role=complementary],.right-panel,.detail-panel,.right-sidebar,.right-pane,.detail-pane,.inspector', (el, r, s) => {
      if (!el.parentElement || el.closest('dialog,[role=dialog],[data-pds-sidebar]:not([data-pds-side=right]),nav,[popover],[role=navigation]') ||
          /absolute|fixed/.test(s.position) || /url\(|image-set\(/.test(s.backgroundImage) ||
          el.querySelector('[aria-busy=true],[role=progressbar],progress:not([value])')) return;
      const main = [...el.parentElement.children].filter(n => n !== el && visible(n) && !n.matches('nav,[data-pds-sidebar]'))
        .map(node => ({node, box:rect(node)}))
        .filter(({box:b}) => b.right <= r.left + 1 && b.top < r.bottom && b.bottom > r.top)
        .sort((a,b) => b.box.width - a.box.width)[0];
      const peer = main?.box;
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
      if (used.gap <= .3 || (used.filled >= .4 && used.gap <= used.filled)) return;
      const cost = crowded(main.node);
      if (cost) return cost + '，右栏有较大空白。试收起右栏能否看全关键内容，常用来对照、定位或切换的右栏可以保留。';
    });
    // Scope this to actual PDS controls. An image, a reading measure or an empty page needs no quota.
    advise('U50', '[data-pds-feedback]>.pds-feedback,[data-pds-sequence]>.pds-sequence', (el, r, s) => {
      if (el.closest('.pds-material-reference,.pds-reference-preview') ||
          el.parentElement.matches('[data-pds-feedback="skeleton"],[data-pds-sequence="shared-object"]') ||
          r.height < controlsHeight(s) * 4 || el.querySelector('img,video,canvas,iframe')) return;
      const sample = s.getPropertyValue('--pds-stage').trim();
      const frame = parseFloat(s.borderTopWidth) && s.backgroundColor !== 'rgba(0, 0, 0, 0)';
      if (!frame || !sample || !el.querySelector('input,button,.d-count,.d-ring,.d-step,.d-link')) return;
      const used = coverage(el, r.top, r.height);
      if (used.filled > 0 && used.filled < .45 && used.gap >= .25)
        return '控件外框占位明显，核对是否带入演示底板或重播区。按内容排布，保留有意留白。';
    });
    advise('U50', collections, (el, r, s) => {
      if (el.closest(quietSpace) || el.closest('nav,aside,[data-pds-sidebar],[role=menu],[role=navigation]')) return;
      const rows = [];
      for (const n of el.children) {
        if (!n.matches(records) ||
            !visible(n) || n.closest('[aria-hidden=true],[aria-busy=true]')) continue;
        const box = rect(n);
        if (box.bottom > 0 && box.top < innerHeight) rows.push(n);
        if (rows.length === 6) break;
      }
      if (rows.length < 3) return;
      // Appending records must not turn deliberate spacing into a warning.
      let tiny = 0;
      for (const row of rows) {
        const key = row.querySelector('h2,h3,h4,[role=heading],.pds-title,.title,[scope=row],strong') || row;
        if (!key.textContent.trim() || !visible(key) || getComputedStyle(row).backgroundImage !== 'none') continue;
        if (parseFloat(getComputedStyle(key).fontSize) < textSize(s) * .9) tiny++;
      }
      if (tiny >= rows.length * 2 / 3) return '多条记录的主要文字小于常规控件文字，请核对相近记录能否直接辨认。';
    });
    advise('U50', 'dialog[open],[role=dialog],.detail-panel', (el, r, s) => {
      const fields = [...el.querySelectorAll('dd,td,[data-field],.detail-specs')].filter(visible);
      if (fields.length < 3 || r.width * r.height >= innerWidth * innerHeight * .18) return;
      const small = fields.filter(n => parseFloat(getComputedStyle(n).fontSize) < textSize(s));
      if (small.length > fields.length / 2)
        return '详情内过半字段小于控件正文。核对关键内容是否比列表更易辨认，次要注释可保留。';
    });
    advise('U50', '[role=toolbar],.filter-bar,.filters,[role=search]', (el, r, s) => {
      const groups = [...el.children].filter(n => visible(n) && n.querySelectorAll('button,[role=tab],[role=radio]').length >= 2);
      for (let i = 1; i < groups.length; i++) {
        const a = rect(groups[i-1]), b = rect(groups[i]), gap = b.top - a.bottom;
        if (gap >= 0 && gap < controlsHeight(s) * .15 && Math.min(a.right,b.right) > Math.max(a.left,b.left))
          return '上下两组筛选只隔 ' + Math.round(gap) + 'px，核对组间层级与常用操作。';
      }
    });
    advise('U51', '.pds-table tbody tr[data-id]:hover .lk,[data-pds-option]:hover [data-pds-sweep]', (el,r,s) => {
      if (forced || el.closest(':focus-visible')) return;
      const line = getComputedStyle(el, '::after');
      if (s.textDecorationLine.includes('underline') || (line.content === '""' && line.display !== 'none' &&
          line.visibility === 'visible' && parseFloat(line.height) > 0 && Number(line.opacity) > 0 &&
          (line.transform === 'none' || new DOMMatrixReadOnly(line.transform).a > .1)))
        return '行悬停已有底色反馈，题名不需要再加下划线。';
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
    // A selector match identifies a measurement target, never a completed interaction.
    return { checked, matched: [...matched], continuousCorners: profiles, pending, issues, warnings };
  }
  /* check-geometry:end */

  /* measure-view:start */
  const matches = (root, selector) => [
    ...(root.matches?.(selector) ? [root] : []),
    ...root.querySelectorAll(selector)
  ];
  // 只在调用时读取实际页面。不注入节点，不改变选择或播放状态。
  // Sample the centre and the four edge midpoints. A bounding box alone ignores
  // sticky bars, overlapping siblings and clipping by a scrollable ancestor.
  function exposure(el, r = el.getBoundingClientRect()) {
    if (!r.width || !r.height || el.checkVisibility?.({ opacityProperty: true, visibilityProperty: true }) === false)
      return { state: 'hidden', centerHit: false };
    if (r.right <= 0 || r.bottom <= 0 || r.left >= innerWidth || r.top >= innerHeight)
      return { state: 'outside', centerHit: false };
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    const dx = Math.min(1, r.width / 2), dy = Math.min(1, r.height / 2);
    const hit = (x, y) => el.contains(document.elementFromPoint(x, y));
    const centerHit = hit(x, y);
    const points = [centerHit, hit(x, r.top + dy), hit(x, r.bottom - dy), hit(r.left + dx, y), hit(r.right - dx, y)];
    return { state: points.every(Boolean) ? 'full' : points.some(Boolean) ? 'partial' : 'blocked', centerHit };
  }

  // Opt in with selectors from the actual page. Report observations, never a density target.
  function measureView({ items, actions, text } = {}, root = document) {
    const viewport = document.compatMode === 'CSS1Compat' ? document.documentElement : document.body;
    const screen = { top: 0, bottom: viewport.clientHeight || innerHeight, left: 0, right: viewport.clientWidth || innerWidth };
    const result = { width: innerWidth, height: innerHeight, cuts: [] };
    // Geometry tells us where an edge falls. A failed hit test (e.g. a sticky
    // bar) cannot tell us how many pixels were covered.
    const limits = new Map([[null, screen], [document.documentElement, screen]]);
    function bounds(el) {
      if (limits.has(el)) return limits.get(el);
      let area = bounds(el.parentElement);
      const s = getComputedStyle(el);
      if (!area || s.clipPath !== 'none' || s.clip !== 'auto' ||
          (area !== screen && ['fixed', 'absolute'].includes(s.position))) {
        area = null;
      } else if (s.overflowY !== 'visible' && s.display !== 'inline' && s.display !== 'contents' &&
                 !(el === document.body && getComputedStyle(document.documentElement).overflowY === 'visible')) {
        const box = el.getBoundingClientRect();
        const top = Math.round(box.top) + el.clientTop, left = Math.round(box.left) + el.clientLeft;
        // Client sizes are in local units, so don't combine scaled bounds
        // with viewport pixels. A clip margin can also extend the padding box.
        if (Math.abs(box.height - el.offsetHeight) > 1 || Math.abs(box.width - el.offsetWidth) > 1 ||
            (s.overflowY === 'clip' && s.overflowClipMargin && s.overflowClipMargin !== '0px')) {
          area = null;
        } else {
          area = { top: Math.max(area.top, top), bottom: Math.min(area.bottom, top + el.clientHeight),
                   left: Math.max(area.left, left), right: Math.min(area.right, left + el.clientWidth) };
        }
      }
      limits.set(el, area);
      return area;
    }
    function cut(el, box, kind, index, line) {
      if (box.bottom <= 0 || box.top >= screen.bottom || box.right <= 0 || box.left >= screen.right) return;
      const area = bounds(line ? el : el.parentElement);
      if (!area || (!line && area !== screen && ['fixed', 'absolute'].includes(getComputedStyle(el).position))) {
        result.uncertain = true;
        return;
      }
      if (box.right <= area.left || box.left >= area.right) return;
      const top = Math.round(box.top), bottom = Math.round(box.bottom);
      const inside = Math.min(area.bottom, bottom) - Math.max(area.top, top);
      if (inside <= 0 || inside === bottom - top) return;
      const entry = { kind, index, top, height: bottom - top, inside };
      if (line) entry.line = line;
      if (top < area.top) entry.topCut = { by: area.top ? 'container' : 'viewport', px: area.top - top };
      if (bottom > area.bottom)
        entry.bottomCut = { by: area.bottom < screen.bottom ? 'container' : 'viewport', px: bottom - area.bottom };
      result.cuts.push(entry);
    }
    function inspect(el, kind, index) {
      const box = el.getBoundingClientRect(), hit = exposure(el, box);
      if (kind && hit.state !== 'hidden' && hit.state !== 'outside') cut(el, box, kind, index);
      return { ...hit, enabled: !el.closest(':disabled,[inert],[aria-disabled=true]') };
    }
    const active = document.activeElement;
    result.focus = active && active !== document.body && root.contains(active) ? inspect(active) : null;
    if (items) {
      const rows = matches(root, items);
      const counts = { total: rows.length, full: 0, partial: 0, outside: 0, blocked: 0, hidden: 0 };
      rows.forEach((row, i) => counts[inspect(row, 'items', i+1).state]++);
      result.items = counts;
    }
    if (actions) result.actions = matches(root, actions).map((el, i) => inspect(el, 'actions', i+1));
    if (text) {
      // A narrow measure can fit the same number of lines but far fewer characters.
      // Read horizontal paragraphs in visual order, keeping inline edits and joined glyphs intact.
      const range = document.createRange(), graphemes = new Intl.Segmenter();
      const blocks = matches(root, text);
      result.text = { blocks: blocks.length, lines: 0, characters: 0 };
      for (const [i, block] of blocks.entries()) {
        const rect = block.getBoundingClientRect();
        if (rect.bottom <= 0 || rect.top >= innerHeight || block.checkVisibility?.({opacityProperty:true, visibilityProperty:true}) === false) continue;
        const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
        let band, line = 0, complete = false;
        function finish() {
          if (complete) result.text.lines++;
          if (band) cut(block, band, 'text', i+1, line);
        }
        function add(r, full) {
          if (!band || r.top + r.height / 2 >= band.bottom) {
            finish();
            line++;
            band = { top: r.top, bottom: r.bottom, left: r.left, right: r.right };
            complete = full;
          } else {
            band.top = Math.min(band.top, r.top);
            band.bottom = Math.max(band.bottom, r.bottom);
            band.left = Math.min(band.left, r.left);
            band.right = Math.max(band.right, r.right);
            complete = complete && full;
          }
        }
        for (let node; (node = walker.nextNode()); ) {
          if (!node.data.trim() || node.parentElement.closest('script,style')) continue;
          range.selectNodeContents(node);
          const box = range.getBoundingClientRect();
          if (box.top >= innerHeight) continue;
          if (box.bottom <= 0) {
            // Preserve line numbers when earlier inline runs have scrolled out.
            for (const r of range.getClientRects()) if (r.width && r.height) add(r, false);
            continue;
          }
          for (const { index, segment } of graphemes.segment(node.data)) {
            if (!segment.trim()) continue;
            range.setStart(node, index);
            range.setEnd(node, index + segment.length);
            const r = range.getBoundingClientRect();
            if (r.top >= innerHeight) break;
            if (!r.width || !r.height) continue;
            const full = exposure(node.parentElement, r).state === 'full';
            if (full) result.text.characters++;
            add(r, full);
          }
        }
        finish();
      }
    }
    return result;
  }
  /* measure-view:end */
  PersonalDesign.checkGeometry = checkGeometry;
  PersonalDesign.measureView = measureView;
  // Standalone sample previews receive this script inline, without the module entry.
  PersonalDesign.checkReady ??= Promise.resolve(true);
  return true;
}
