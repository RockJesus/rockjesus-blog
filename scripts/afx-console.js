/* {% afxconsole %} —— 把 /alienfx/ 灯控台嵌进任意文章正文。
 *
 * 为什么不把 app.js 与 50 多个 DOM 节点复制进文章：
 *   控制台是一份实现（source/alienfx/），改协议、改帧、改容错都只在一个地方。
 *   文章里如果长出一份自己的副本，两边迟早漂移 —— 之前 AW558 连不上那轮，
 *   就是因为「以为改了、实际跑的是旧缓存」。
 *   所以文章里嵌同源的 /alienfx/?embed=1，iframe 自带 WebHID 权限（同源默认允许
 *   hid 特性，已在 Chromium 里验证 document.permissionsPolicy.allowsFeature('hid')
 *   为 true），并把自己的真实内容高度 postMessage 回宿主，宿主设成 iframe 高度，
 *   于是没有内层滚动条，看起来就是文章的一部分。
 *
 * 用法（md 正文里单独一行）：
 *   {% afxconsole %}
 *   {% afxconsole minheigh=760 %}
 */
'use strict';

const DEFAULTS = { minheight: 820 };

function parseArgs(args) {
  const out = Object.assign({}, DEFAULTS);
  (args || []).forEach(function (raw) {
    const m = String(raw).split('=');
    if (m.length !== 2) return;
    const k = m[0].trim().toLowerCase();
    const v = m[1].trim().replace(/^["']|["']$/g, '');
    if (k === 'minheight') {
      const n = parseInt(v, 10);
      if (!isNaN(n) && n >= 320) out.minheight = n;
    }
  });
  return out;
}

hexo.extend.tag.register('afxconsole', function (args) {
  const opt = parseArgs(args);
  const ver = String((hexo.config && hexo.config.version) || '').trim();
  const q = ver ? '?embed=1&v=' + encodeURIComponent(ver) : '?embed=1';

  return [
    '<div class="rj-afx-console">',
    '  <div class="rj-afx-console__bar" role="presentation">',
    '    <span class="rj-afx-console__led" aria-hidden="true"></span>',
    '    <span class="rj-afx-console__title">AlienFX 灯控台 · WebHID</span>',
    '    <span class="rj-afx-console__tip">Chrome / Edge · 需点一次授权</span>',
    '    <a class="rj-afx-console__open" href="/alienfx/" target="_blank" rel="noopener">独立打开 ↗</a>',
    '  </div>',
    '  <iframe class="rj-afx-console__frame" title="AlienFX 灯控台"',
    '    src="/alienfx/' + q + '" allow="hid" loading="lazy"',
    '    referrerpolicy="same-origin" scrolling="no"',
    '    style="min-height:' + opt.minheight + 'px"></iframe>',
    '</div>',
    '<style>',
    '.rj-afx-console{margin:26px 0; border-radius:20px; overflow:hidden;',
    '  border:1px solid rgba(255,255,255,.10);',
    '  background:linear-gradient(180deg,rgba(10,10,16,.96),rgba(7,7,11,.98));',
    '  box-shadow:0 26px 70px -34px rgba(0,0,0,.95), inset 0 1px 0 rgba(255,255,255,.06);}',
    '.rj-afx-console__bar{display:flex; align-items:center; gap:10px; padding:11px 16px;',
    '  border-bottom:1px solid rgba(255,255,255,.08);',
    '  background:linear-gradient(90deg,rgba(168,85,247,.10),rgba(34,211,238,.06) 60%,transparent);}',
    '.rj-afx-console__led{width:9px; height:9px; border-radius:50%; flex:0 0 auto;',
    '  background:#4ade80; box-shadow:0 0 12px rgba(74,222,128,.75);',
    '  animation:rjAfxBreath 2.6s ease-in-out infinite;}',
    '@keyframes rjAfxBreath{0%,100%{opacity:1; transform:scale(1)}50%{opacity:.5; transform:scale(.84)}}',
    '.rj-afx-console__title{font-size:12.5px; font-weight:600; letter-spacing:.02em; color:#e9e9f2}',
    '.rj-afx-console__tip{font-size:11px; color:#6c6c80}',
    '.rj-afx-console__open{margin-left:auto; font-size:12px; color:#c4b5fd; text-decoration:none;',
    '  padding:4px 10px; border-radius:8px; border:1px solid rgba(168,85,247,.28);',
    '  background:rgba(168,85,247,.10); transition:.18s ease;}',
    '.rj-afx-console__open:hover{background:rgba(168,85,247,.20); border-color:rgba(168,85,247,.55); color:#f3e8ff;}',
    '.rj-afx-console__frame{display:block; width:100%; border:0; background:#07070b; color-scheme:dark;}',
    '/* 桌面宽屏：在无侧栏（aside:false）的正文里向两侧各撑 190px，控制台切到双列布局 */',
    '@media (min-width:1024px){',
    '  .rj-afx-console{--rjw:min(calc(100% + 380px), calc(100vw - 56px));',
    '    width:var(--rjw); margin-left:calc((100% - var(--rjw)) / 2);}',
    '}',
    '@media (max-width:600px){',
    '  .rj-afx-console{border-radius:14px; width:calc(100% + 34px); margin-left:-17px; margin-right:-17px}',
    '  .rj-afx-console__tip{display:none}',
    '  .rj-afx-console__bar{padding:9px 12px}',
    '}',
    '</style>',
    '<script>(function(){',
    '  if (window.__rjAfxConsoleBound) return;',
    '  window.__rjAfxConsoleBound = true;',
    '  function fit(ev){',
    '    var d = ev.data;',
    '    if (!d || typeof d.rjAfxHeight !== "number") return;',
    '    var frames = document.querySelectorAll(".rj-afx-console__frame");',
    '    for (var i = 0; i < frames.length; i++) {',
    '      if (frames[i].contentWindow === ev.source) {',
    '        var h = Math.max(320, Math.round(d.rjAfxHeight));',
    '        if (Math.abs((parseInt(frames[i].style.height, 10) || 0) - h) > 2) frames[i].style.height = h + "px";',
    '      }',
    '    }',
    '  }',
    '  window.addEventListener("message", fit);',
    '})();</script>'
  ].join('\n');
}, { ends: false });
