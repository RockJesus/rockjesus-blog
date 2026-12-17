---
title: '关于 About'
noindex: false
date: 2021-10-25 10:08:16
updated: 2026-12-17 22:30:00
---

**这是一个关于「外星人装 macOS」的站点 👽🍎**

这里不卖课、不放下载站的墙。写的都是我自己在一台台 Alienware 上踩过的东西：
哪些机型能装、哪版 BIOS 要动什么、哪个 USB 口能点灯、哪个 kext 又挂了。

## 站上有什么

- **[AlienMAC 原生灯控](/light/)** — macOS 下不装驱动、不开 SIP、不用虚拟机，直接在菜单栏控制 17 R4 的键盘四区与整机 13 个灯区。
- **[AlienFX 网页灯控台](/alienfx-deck/)** — 纯浏览器点亮 Alienware：接 AlienFX HID，兼容 APIv0–v8 分级协议，笔记本、台式机、显示器、键盘、鼠标都能试。
- **[文章归档](/archives/)** — 从 2019 年的 ALC269 低音炮，到 OpenCore 时代的 EFI 整理，按年份排着。
- **[留言板](/messageboard/)** — 装机问题、机型上报、想让我加支持的设备，都丢这里。

## 在维护的项目

| 项目 | 说明 |
| --- | --- |
| [AlienMAC](https://github.com/RockJesus/AlienMAC) | macOS 原生 AlienFX 灯控（Swift，IOKit HID 直连） |
| [Alienware-Hackintosh](https://github.com/RockJesus/Alienware-Hackintosh) | 按机型整理的 Clover / OpenCore 引导与驱动集合 |
| [Alienware-Opencore-Theme](https://github.com/RockJesus/Alienware-Opencore-Theme) | OpenCore 开机主题 |
| [rockjesus-blog](https://github.com/RockJesus/rockjesus-blog) | 本站源码：Hexo + Butterfly 深度定制 |

Home Assistant 侧的福特派 / 林肯 / 物业宝等自定义集成也在同一个账号下维护，仓库列表里能看到。

## 这个站怎么搭的

Hexo 6.3 + Butterfly 4.5，主题被改得比较多：自绘 SVG 图标、液态玻璃岛（LeiBox 组件编译成 `islands.js`）、自托管音乐播放器、灯控台作为文章内嵌模块注入。所有改动有版本号，发版记录在 [Releases](https://github.com/RockJesus/rockjesus-blog/releases)。

## 找我

- GitHub：[RockJesus](https://github.com/RockJesus) ｜ Gitee：[rockjesus](https://gitee.com/rockjesus)
- QQ 群 / 公众号 / 打赏码都在 **[留言板](/messageboard/)** 顶部，扫码直接进。
- 想让我加某台 Alienware 的灯控支持：带上机型和 `VID/PID` 提 [issue](https://github.com/RockJesus/AlienMAC/issues)。
