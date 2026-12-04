---
title: 'AlienFX 灯控台：用浏览器点亮整台 Alienware'
description: '不装软件、不装驱动，Chrome 里直接和 Alienware 的灯控芯片对话：笔记本、台式机、显示器、键盘、鼠标，9 种 AlienFX 协议族自动识别。'
date: 2026-12-02 23:40:00
updated: 2026-12-02 23:40:00
cover: /img/alienfx-deck-cover.webp
top_img: false
aside: false
---

<div class="rj-deck">
  <canvas class="rj-deck-fx" aria-hidden="true"></canvas>
  <span class="rj-deck-glow" aria-hidden="true"></span>
  <span class="rj-deck-floor" aria-hidden="true"></span>
  <span class="rj-deck-sweep" aria-hidden="true"></span>
  <div class="rj-deck-body">
    <div class="rj-deck-eyebrow"><i class="rj-deck-pulse"></i>ROCKJESUS HARDWARE LAB<span class="rj-deck-eyebrow-x"><span class="rj-deck-sep"></span>WEBHID</span></div>
    <div class="rj-deck-mark" aria-hidden="true">
      <span class="rj-deck-ring"></span>
      <span class="rj-deck-ring rj-deck-ring-2"></span>
      <i class="iconfont icon-aliens-fill rj-deck-glyph"></i>
    </div>
    <div class="rj-deck-word-wrap"><span class="rj-deck-word">ALIENFX</span></div>
    <p class="rj-deck-tag"><b>一块面板</b>，点亮整台 Alienware</p>
    <div class="rj-deck-roles"><span>笔记本</span><span>台式机</span><span>显示器</span><span>键盘</span><span>鼠标</span><span>AW558</span></div>
    <div class="rj-deck-rail"><span class="rj-deck-proto">v2</span><span class="rj-deck-proto">v3</span><span class="rj-deck-proto">v4</span><span class="rj-deck-proto">v5</span><span class="rj-deck-proto">v6</span><span class="rj-deck-proto">v7</span><span class="rj-deck-proto">v8</span><span class="rj-deck-proto">v9</span><span class="rj-deck-proto is-hot">AW558</span></div>
    <a class="rj-deck-cta" href="#afx-console">
      <span class="rj-deck-eq" aria-hidden="true"><span style="--h:55%"></span><span style="--h:90%"></span><span style="--h:70%"></span><span style="--h:100%"></span><span style="--h:45%"></span><span style="--h:80%"></span><span style="--h:60%"></span><span style="--h:95%"></span></span>
      <span class="rj-deck-cta-t">进入灯控台</span>
      <svg class="rj-deck-arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6"/></svg>
    </a>
    <p class="rj-deck-note">Chrome / Edge · 本地直连 · 不装软件</p>
  </div>
</div>

> 浏览器直接握住 Alienware 的灯控芯片：点一下按钮，Windows 上的 AWCC、Mac 上的 AlienMAC 都不用开。

## 它是什么

下面那块面板就是 AlienFX 控制台本体，直接长在这篇正文里——没有第二个页面，也没有拿 iframe 套一层。用 WebHID 拿到设备句柄后，它按 HID 描述符（厂商、报文长度、usage page）自动判断这块硬件属于哪一代 AlienFX 协议，再用对应的帧格式下发颜色、亮度和模式。

它不经过任何服务器：灯效指令从你的浏览器直接写进 USB/蓝牙设备。

- **零安装**：不需要 kext、不需要虚拟声卡，也不装第三方驱动
- **零后台**：关掉标签页，控制权就还给系统
- **协议自适应**：9 种协议族自动识别，不是一张写死 PID 的名单
- **同一块面板**：笔记本键盘、台式机机身、显示器底座、键鼠外设共用一套灯区操作

## 支持的设备

按 AlienFX 协议族划分，同一族的不同型号共用帧格式：

| 协议族 | 报文长度 | 覆盖设备 |
| --- | --- | --- |
| v2 | 9 B | M11x / M14x / M15x / 13 R2 / 17 R3 等早期机型 |
| v3 | 12 B | 17 R4 / 17 R5 世代笔记本 |
| v4 | 34 B | m15 / m17 系列、Aurora R10 及以上、Dell G 系列 |
| v5 | 64 B | 支持逐键 RGB 的 Alienware 键盘 |
| v6 | 65 B | Alienware 显示器（AW3423DWF 另有 192 B 链路） |
| v7 | 65 B | Alienware 鼠标，含 AW558 |
| v8 | 65 B | AW768、AW410K 等外设键盘 |
| v9 | 65 B | 新一代外设 |

另外单独适配了 **AW3423DWF**：它走 `0xFFDA` usage page，一帧 192 字节，灯区按 zone id 寻址，和通用 v6 帧不是一套。

## 就地控制（不用跳页）

下面这块就是控制台本体，整块落在正文里：授权一次，灯效模式、灯区、外设面板都在这里操作。控制坞钉在视口顶部不动，往下翻灯区、日志、试控台都不会丢掉状态栏；试控台、协议谱系、设备覆盖这些参考面板也都在同一页里，接着往下翻就能看到。

原来那个独立地址 `/alienfx/` 已经撤掉，老链接访问会自动跳到本文。

{% afxconsole %}

如果这块面板里连按钮和灯区都没出现，说明脚本没跑起来——换 Chrome 或 Edge 打开本页，并确认没有拦截第三方脚本。

## 怎么用

1. 用 Chrome 或 Edge 打开本页 [https://rockjesus.cn/alienfx-deck/](https://rockjesus.cn/alienfx-deck/)，控制台就在下面的正文里
2. 点「连接设备」，在浏览器弹窗里勾选你的 Alienware 硬件，授予 HID 权限（AW558 只会列出可写的 `0x000C/0x01` 一条；若列表里仍有打不开的条目，点「全部 HID」一次勾上，右上「接口体检」会标出哪条可写）
3. 页面识别出协议族后，直接在灯区条上拖颜色、调亮度
4. 想换机器：断开重连即可，同一页面可以依次连接多台设备

## 验证到哪一步了（说实话）

- **真机跑通**：17 R4 的 11 个灯区、AW558 鼠标，逐区上色与亮度都实测过；AW558 在 macOS 上经 IOKit 复核，`000C/01` 可打开并接受 64B 报告，`0001/02`、`0001/06` 被系统独占（`kIOReturnNotPermitted`）
- **按 SDK 抄写、等真机**：v2 / v4 / v5 / v6 / v7 / v8 的帧结构来自 AlienFX-SDK 与 alien-tools 的实现，逻辑一致但没有对应机器复测
- **浏览器到不了的地方**：Aurora R7 那代走 ACPI（v0）、v1 已被官方弃用；纯耳机类设备本身没有灯区

如果你手上是表里其它型号，连上后把控制台打印的协议识别结果发我，就能把对应那一行从「抄写」改成「实测」。

---

<div class="rj-deck-cta-line"><a class="rj-deck-cta rj-deck-cta--inline" href="#afx-console"><span class="rj-deck-cta-t">回到控制台</span><svg class="rj-deck-arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6"/></svg></a></div>
