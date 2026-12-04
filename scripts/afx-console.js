/* {% afxconsole %} —— 把 AlienFX 灯控台整块内联进文章正文（不再有独立的 /alienfx/ 页面）。
 *
 * 结构：
 *   scripts/afx-console/console.fragment.html  面板本体（dock + 灯区 + 试控台 + 谱系 + 日志 + 设备 + 覆盖 + 说明 + 来源）
 *   source/alienfx/app.js                      灯控逻辑（同一份实现，文章页与任何页面共用）
 *   source/alienfx/device-init.json            AWCC 实抓帧，供「校验灯区表」反查
 *
 * 为什么不塞 iframe：整块面板直接长在正文里，控制坞的 position:sticky 才能真的钉在视口顶部；
 * 面板里所有 CSS 都已按 .afx-root 前缀收窄（见 scripts/afx-console/console.fragment.html 顶部），
 * 既不污染主题样式，也不被主题的 button/table/input 规则改掉。
 *
 * 用法（md 正文里单独一行）：
 *   {% afxconsole %}
 */
'use strict';

const fs = require('fs');
const path = require('path');

const FRAG_PATH = path.join(__dirname, 'afx-console', 'console.fragment.html');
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
    '    <span class="rj-afx-console__led" aria-hidden="true"></span>',
    '    <span class="rj-afx-console__title">AlienFX 灯控台 · WebHID</span>',
    '    <span class="rj-afx-console__tip">Chrome / Edge · 需点一次授权</span>',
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
    '  function sync(){',
    '    raf = 0;',
    '    var t = 0;',
    '    if (nav) { var r = nav.getBoundingClientRect(); if (r.bottom > 0 && r.bottom < 220) t = Math.round(r.bottom); }',
    '    root.style.setProperty("--afxTop", t + "px");',
    '  }',
    '  function queue(){ if (!raf) raf = requestAnimationFrame(sync); }',
    '  window.addEventListener("scroll", queue, { passive: true });',
    '  window.addEventListener("resize", queue, { passive: true });',
    '  if (window.MutationObserver && nav) new MutationObserver(queue).observe(nav, { attributes: true, attributeFilter: ["class"] });',
    '  sync();',
    '})();</script>',
    '<style>',
    '.rj-afx-console{margin:26px 0; border-radius:20px;',
    '  border:1px solid rgba(255,255,255,.10);',
    '  background:linear-gradient(180deg,rgba(10,10,16,.995),rgba(7,7,11,1));',
    '  box-shadow:0 26px 70px -34px rgba(0,0,0,.95), inset 0 1px 0 rgba(255,255,255,.06);',
    '  overflow:clip; container-type:inline-size;}',
    '/* 有侧栏时正文只有 600-720px，窄容器下把双栏收成单栏，避免右栏被挤扁 */',
    '@container (max-width:660px){',
    '  .afx-root .grid{grid-template-columns:1fr; margin-top:16px}',
    '  .afx-root .log{height:250px}',
    '}',
    '.rj-afx-console__bar{display:flex; align-items:center; gap:10px; padding:11px 16px;',
    '  border-bottom:1px solid rgba(255,255,255,.08); border-radius:20px 20px 0 0;',
    '  background:linear-gradient(90deg,rgba(168,85,247,.10),rgba(34,211,238,.06) 60%,transparent);}',
    '.rj-afx-console__led{width:9px; height:9px; border-radius:50%; flex:0 0 auto;',
    '  background:#4ade80; box-shadow:0 0 12px rgba(74,222,128,.75);',
    '  animation:rjAfxBreath 2.6s ease-in-out infinite;}',
    '@keyframes rjAfxBreath{0%,100%{opacity:1; transform:scale(1)}50%{opacity:.5; transform:scale(.84)}}',
    '.rj-afx-console__title{font-size:12.5px; font-weight:600; letter-spacing:.02em; color:#e9e9f2}',
    '.rj-afx-console__tip{font-size:11px; color:#6c6c80}',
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
    '  .rj-afx-console{border-radius:14px; width:calc(100% + 34px); margin-left:-17px; margin-right:-17px}',
    '  .rj-afx-console__tip{display:none}',
    '  .rj-afx-console__bar{padding:9px 12px}',
    '}',
    '</style>'
  ].join('\n');
}, { ends: false });
