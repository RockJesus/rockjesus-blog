---
title: '留言板 Messageboard'
date: 2021-10-25 10:08:16
updated: 2026-12-18 21:40:00
---

**装机卡住、机型要上报、想让我加某台 Alienware 的灯控支持——留言、提 issue、进群都行。下面这几个是我常在的号。**

## 社群 · 关注

<div class="rj-mb-grid">
  <a class="rj-mb-tile" href="/img/qq.png" target="_blank" rel="noopener">
    <i class="fab fa-qq"></i><b>外星人黑苹果 QQ 群</b><span>点开扫码进群，装机问题最快有人答</span>
  </a>
  <a class="rj-mb-tile" href="/img/gzh.jpg" target="_blank" rel="noopener">
    <i class="fab fa-weixin"></i><b>微信公众号</b><span>长文教程与版本更新</span>
  </a>
  <a class="rj-mb-tile" href="/img/sph.jpg" target="_blank" rel="noopener">
    <i class="fas fa-video"></i><b>视频号</b><span>装机实录、EFI 调试过程</span>
  </a>
  <a class="rj-mb-tile" href="/img/dou.png" target="_blank" rel="noopener">
    <i class="fab fa-tiktok"></i><b>抖音</b><span>一分钟讲清一个坑</span>
  </a>
  <a class="rj-mb-tile" href="/img/dy.jpg" target="_blank" rel="noopener">
    <i class="fas fa-film"></i><b>电影公众号</b><span>另一个号，聊片不谈技术</span>
  </a>
  <a class="rj-mb-tile" href="/img/az.jpg" target="_blank" rel="noopener">
    <i class="fab fa-apple"></i><b>黑苹果安装</b><span>不想自己折腾可以找我代装</span>
  </a>
</div>

## 打赏

<div class="rj-mb-grid rj-mb-grid--three">
  <a class="rj-mb-tile" href="/img/wx.png" target="_blank" rel="noopener">
    <i class="fab fa-weixin"></i><b>微信</b><span>点开扫码</span>
  </a>
  <a class="rj-mb-tile" href="/img/zfb.png" target="_blank" rel="noopener">
    <i class="fab fa-alipay"></i><b>支付宝</b><span>点开扫码</span>
  </a>
  <a class="rj-mb-tile" href="/img/zsm.png" target="_blank" rel="noopener">
    <i class="fas fa-qrcode"></i><b>赞赏码</b><span>点开扫码</span>
  </a>
</div>

## 技术资源

<div class="rj-mb-chips">
  <a class="rj-mb-chip" href="https://alienware.com" target="_blank" rel="noopener"><i class="iconfont icon-aliens-fill"></i>Alienware</a>
  <a class="rj-mb-chip" href="https://www.apple.com/macos/" target="_blank" rel="noopener"><i class="fab fa-apple"></i>macOS</a>
  <a class="rj-mb-chip" href="https://www.microsoft.com/en-us/windows/" target="_blank" rel="noopener"><i class="fab fa-windows"></i>Windows</a>
  <a class="rj-mb-chip" href="https://github.com/acidanthera/OpenCorePkg" target="_blank" rel="noopener"><i class="fab fa-opera"></i>OpenCore</a>
  <a class="rj-mb-chip" href="https://github.com/CloverHackyColor/CloverBootloader" target="_blank" rel="noopener"><i class="fab fa-apple"></i>Clover</a>
  <a class="rj-mb-chip" href="https://bbs.pcbeta.com/" target="_blank" rel="noopener"><i class="fab fa-canadian-maple-leaf"></i>远景论坛</a>
  <a class="rj-mb-chip" href="https://www.tonymacx86.com/" target="_blank" rel="noopener"><i class="fab fa-tumblr"></i>TonyMacx86</a>
  <a class="rj-mb-chip" href="https://github.com/acidanthera" target="_blank" rel="noopener"><i class="fab fa-github"></i>Acidanthera</a>
  <a class="rj-mb-chip" href="https://github.com/RockJesus" target="_blank" rel="noopener"><i class="fab fa-github"></i>我的 GitHub</a>
</div>

## 站点数据

<div class="rj-mb-stats" id="rj-mb-stats">
  <a class="rj-mb-stat" href="https://github.com/RockJesus" target="_blank" rel="noopener">
    <b data-rj-stat="stars">345</b><span>Stars</span>
  </a>
  <a class="rj-mb-stat" href="https://github.com/RockJesus" target="_blank" rel="noopener">
    <b data-rj-stat="followers">95</b><span>Followers</span>
  </a>
  <a class="rj-mb-stat rj-mb-stat--text" href="https://github.com/RockJesus/Alienware-Hackintosh/releases" target="_blank" rel="noopener">
    <b>历代版本</b><span>Releases 下载</span>
  </a>
</div>

<script>
(function () {
  var box = document.getElementById('rj-mb-stats')
  if (!box || box.dataset.rjDone === '1') return
  box.dataset.rjDone = '1'
  var set = function (key, val) {
    var el = box.querySelector('[data-rj-stat="' + key + '"]')
    if (el && val != null) el.textContent = val
  }
  fetch('https://api.github.com/users/RockJesus')
    .then(function (r) { return r.ok ? r.json() : null })
    .then(function (d) { if (d) set('followers', d.followers) })
    .catch(function () {})
  fetch('https://api.github.com/users/RockJesus/repos?per_page=100&sort=updated')
    .then(function (r) { return r.ok ? r.json() : null })
    .then(function (list) {
      if (!list || !Array.isArray(list)) return
      var sum = list.reduce(function (a, r) { return a + (r.stargazers_count || 0) }, 0)
      set('stars', sum)
    })
    .catch(function () {})
})()
</script>
