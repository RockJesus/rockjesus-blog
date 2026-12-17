/* {% afxconsole %} —— 把 AlienFX 灯控台整块内联进文章正文（不再有独立的 /alienfx/ 页面）。
 *
 * 结构：
 *   _fragments/afx-console/console.fragment.html  面板本体（dock + 灯区 + 试控台 + 谱系 + 日志 + 设备 + 覆盖 + 说明 + 来源）
 *   source/alienfx/app.js                      灯控逻辑（同一份实现，文章页与任何页面共用）
 *   source/alienfx/device-init.json            AWCC 实抓帧，供「校验灯区表」反查
 *
 * 为什么不塞 iframe：整块面板直接长在正文里，控制坞的 position:sticky 才能真的钉在视口顶部；
 * 面板里所有 CSS 都已按 .afx-root 前缀收窄（见 _fragments/afx-console/console.fragment.html 顶部），
 * 既不污染主题样式，也不被主题的 button/table/input 规则改掉。
 *
 * 用法（md 正文里单独一行）：
 *   {% afxconsole %}
 */
'use strict';

const fs = require('fs');
const path = require('path');

const FRAG_PATH = path.join(__dirname, '..', '_fragments', 'afx-console', 'console.fragment.html');
let fragCache = null;

function fragment() {
  if (fragCache === null) fragCache = fs.readFileSync(FRAG_PATH, 'utf8');
  return fragCache;
}

hexo.extend.tag.register('afxconsole', function () {
  const ver = String((hexo.config && hexo.config.version) || '').trim();
  const src = '/alienfx/app.js' + (ver ? '?v=' + encodeURIComponent(ver) : '');

  return [
    '<div class="rj-afx-console" id="afx-console">',
    '  <div class="rj-afx-console__bar" role="presentation">',
    '    <span class="rj-afx-console__bolt" aria-hidden="true">',
    '      <svg viewBox="0 0 24 24" fill="none"><path d="M13.4 2.4 4.6 13.7h5.2l-1 7.9 8.9-11.4h-5.2l.9-7.8Z" fill="currentColor"/></svg>',
    '    </span>',
    '    <span class="rj-afx-console__title">灯控台</span>',
    '    <span class="rj-afx-console__badge">WebHID</span>',
    '    <span class="rj-afx-console__tip">Chrome / Edge · 需点一次授权</span>',
    '    <span class="rj-afx-console__spacer"></span>',
    '    <span class="rj-afx-console__ver">v' + ver + '</span>',
    '  </div>',
    '  <div class="rj-afx-console__body">',
    fragment(),
    '  </div>',
    '</div>',
    '<script src="' + src + '" defer></script>',
    '<script>(function(){',
    '  var root = document.getElementById("afxRoot");',
    '  if (!root || root.__afxTopBound) return;',
    '  root.__afxTopBound = true;',
    '  var nav = document.getElementById("nav"), raf = 0;',
    '  var head = document.getElementById("page-header");',
    '  var dock = root.querySelector(".dock");',
    '  var dockInset = dock ? dock.offsetTop : 0;   /* 线性位置，吸顶后可量不到，先记下 */',
    '  var wide = window.matchMedia ? window.matchMedia("(min-width:701px)") : null;',
    '  /* 滚动到控制坞之后，把坞压成一条：只留状态 + 灯效模式 + 基色亮度，',
    '     让灯区和日志多露出来；回到坞上方自动展开。 */',
    '  function syncDock(stickTop){',
    '    if (!dock) return;',
    '    var top = root.getBoundingClientRect().top + dockInset;',
    '    /* 只在坞真正吸顶之后压缩，避免没滚到就跳一下 */',
    '    var min = (!wide || wide.matches) && (top <= stickTop + 2);',
    '    if (min !== dock.classList.contains("is-min")) dock.classList.toggle("is-min", min);',
    '  }',
    '  function sync(){',
    '    raf = 0;',
    '    var t = 0;',
    '    if (nav) {',
    '      var r = nav.getBoundingClientRect(), nh = nav.offsetHeight || 60;',
    '      /* 导航是 fixed、上滚才滑下来；过渡中别跟着抖，过半才认它出现 */',
    '      if (r.bottom > nh / 2 && r.bottom <= nh + 4) t = nh;',
    '    }',
    '    root.style.setProperty("--afxTop", t + "px");',
    '    syncDock(t);',
    '  }',
    '  function queue(){ if (!raf) raf = requestAnimationFrame(sync); }',
    '  /* 导航是滚动方向驱动的 0.3s 过渡，一次 scroll 事件量不准，采样到稳定为止 */',
    '  var settleUntil = 0, settling = false;',
    '  function settle(){',
    '    settleUntil = performance.now() + 700;',
    '    if (settling) return;',
    '    settling = true;',
    '    (function step(){',
    '      sync();',
    '      if (performance.now() < settleUntil && window.requestAnimationFrame) requestAnimationFrame(step);',
    '      else settling = false;',
    '    })();',
    '  }',
    '  window.addEventListener("scroll", settle, { passive: true });',
    '  window.addEventListener("resize", settle, { passive: true });',
    '  if (window.MutationObserver) {',
    '    var mo = new MutationObserver(queue), opt = { attributes: true, attributeFilter: ["class", "style"] };',
    '    if (nav) mo.observe(nav, opt);',
    '    if (head) mo.observe(head, opt);',
    '  }',
    '  sync();',
    '})();</script>',
    '<style>',
    '.rj-afx-console{position:relative; margin:26px 0; border-radius:16px;',
    '  border:1px solid rgba(255,255,255,.09);',
    /* 外壳从「实心黑」改成半透玻璃：星云能透上来，里面那些玻璃卡才有东西可折射 */
    '  background:linear-gradient(180deg,rgba(10,10,16,.74),rgba(7,7,11,.82));',
    '  -webkit-backdrop-filter:blur(26px) saturate(1.25); backdrop-filter:blur(26px) saturate(1.25);',
    '  box-shadow:0 30px 80px -40px rgba(0,0,0,.95),0 0 0 1px rgba(168,85,247,.06),inset 0 1px 0 rgba(255,255,255,.08);',
    '  /* 不能 overflow:clip：那会让坞的 position:sticky 失效 */',
    '  container-type:inline-size;}',
    '/* 顶部细网格 + 两角品牌晕：与侧栏那张卡同一块底纹 */',
    '.rj-afx-console::before{content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none;',
    '  background:',
    '    linear-gradient(rgba(255,255,255,.028) 1px,transparent 1px) 0 0/24px 24px,',
    '    linear-gradient(90deg,rgba(255,255,255,.028) 1px,transparent 1px) 0 0/24px 24px;',
    '  -webkit-mask-image:radial-gradient(120% 46% at 50% 0,#000 0%,transparent 70%);',
    '  mask-image:radial-gradient(120% 46% at 50% 0,#000 0%,transparent 70%); opacity:.7;}',
    '.rj-afx-console::after{content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none;',
    '  background:radial-gradient(64% 34% at 50% -8%,rgba(168,85,247,.13),transparent 70%);}',
    '/* 有侧栏时正文只有 600-720px，窄容器下把双栏收成单栏，避免右栏被挤扁 */',
    '@container (max-width:880px){',
    '  .afx-root .grid{grid-template-columns:1fr; margin-top:14px}',
    '  .afx-root .log{height:250px}',
    '}',
    '.rj-afx-console__bar{position:relative; display:flex; align-items:center; gap:8px; padding:11px 15px;',
    '  border-bottom:1px solid rgba(255,255,255,.075); border-radius:16px 16px 0 0;',
    '  background:linear-gradient(90deg,rgba(168,85,247,.14),rgba(34,211,238,.06) 55%,transparent);}',
    '/* ⚡ 与侧栏卡标题前那枚闪电同形：紫 → 青渐变填充 */',
    '.rj-afx-console__bolt{flex:0 0 auto; width:15px; height:15px; color:#b98bfb;}',
    '.rj-afx-console__bolt svg{display:block; width:100%; height:100%;',
    '  filter:drop-shadow(0 0 7px rgba(168,85,247,.75));}',
    '.rj-afx-console__title{font-size:13.4px; font-weight:700; letter-spacing:.02em; color:#f2f0fc}',
    '.rj-afx-console__badge{font-size:10.5px; letter-spacing:.12em; font-weight:600; padding:2px 7px; border-radius:999px;',
    '  color:#a5f3fc; border:1px solid rgba(34,211,238,.32); background:rgba(34,211,238,.10);}',
    '.rj-afx-console__tip{font-size:10.6px; color:#8a8aa0; border-left:1px solid rgba(255,255,255,.12); padding-left:9px}',
    '.rj-afx-console__spacer{flex:1 1 auto}',
    '.rj-afx-console__ver{font-size:10.5px; font-family:ui-monospace,Menlo,monospace; color:#8b8ba4;',
    '  border:1px solid rgba(255,255,255,.12); border-radius:999px; padding:2px 8px;}',
    '.rj-afx-console__body{display:block;}',
    '/* 默认贴合正文宽度；只有正文没有侧栏（aside 缺失）时才向两侧各撑 190px，',
    '   避免越过 #aside-content 压住侧栏 */',
    '.rj-afx-console{width:100%;}',
    '@supports selector(:has(*)){',
    '  @media (min-width:1024px){',
    '    #content-inner:not(:has(#aside-content)) .rj-afx-console{--rjw:min(calc(100% + 380px), calc(100vw - 56px));',
    '      width:var(--rjw); margin-left:calc((100% - var(--rjw)) / 2);}',
    '  }',
    '}',
    '@media (max-width:600px){',
    '  /* 手机上一屏十张卡已经很多合成层，外壳这块大背景不再实时模糊，只留半透 */',
    '  .rj-afx-console{-webkit-backdrop-filter:none!important; backdrop-filter:none!important;',
    '    background:linear-gradient(180deg,rgba(10,10,16,.8),rgba(7,7,11,.84))}',
    '  .rj-afx-console{border-radius:14px; width:calc(100% + 34px); margin-left:-17px; margin-right:-17px}',
    '  .rj-afx-console__tip{display:none}',
    '  .rj-afx-console__bar{padding:9px 12px; gap:8px}',
    '}',
    '</style>'
  ].join('\n');
}, { ends: false });
