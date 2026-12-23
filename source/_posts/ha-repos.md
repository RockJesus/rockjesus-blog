---
title: '把家接进 Home Assistant：我自研的 18 个 HA 项目全览'
description: '地图卡片、车辆接入、物业门禁、全屋 RGB、AI 任务、SSL 证书……把这几年为自家 HA 写的 18 个仓库按「前端卡片 / 设备接入 / 基础设施」三类整理，逐个配图说明它解决什么问题。'
date: 2026-12-23 23:40:00
updated: 2026-12-23 23:40:00
cover: /img/ha-repos/neon-theme.jpg
categories:
  - Home Assistant
tags:
  - home-assistant
  - hacs
  - lovelace
  - 智能家居
  - 自研
---

我家的 Home Assistant 不是「装个集成、拖几张官方卡片」就完事的那种。车要能远程开空调、单元门要能在 HA 里开、小区访客按门铃要能自动开门并留张抓拍、灯带要能跟着音乐跳、地图底图不能被墙挡住、证书要能自己续……这些需求市面上要么没有、要么是国外方案水土不服，于是就有了下面这 18 个仓库。

它们有一个共同点：**都是我自己家里真实在跑的**，不是写完就丢的 demo。其中 10 个已经进了 HACS 默认仓库（搜索即装），其余按自定义仓库或手动方式安装。

# 一览表

| 项目 | 类型 | HACS | 一句话 |
| --- | --- | --- | --- |
| [ha-map-cn](#ha-map-cn) | 卡片 | 默认仓库 | 国内底图直连的地图卡片 |
| [ha-music](#ha-music) | 卡片 | 自定义 | 七套主题的玻璃音乐播放器 |
| [ha-car](#ha-car) | 卡片 | 自定义 | 福特派/林肯之道的爱车仪表台 |
| [nexus-home-3d](#nexus-home-3d) | 卡片 | 自定义 | 三层楼的赛博朋克 3D 家宅 |
| [ha-theme-neon-grid](#ha-theme-neon-grid) | 主题 | 自定义 | 夜城青 / 等离子紫双主题 |
| [ha-neon-wallpapers](#ha-neon-wallpapers) | 壁纸 | 无 | 主题配套的 HUD 深空底纹 |
| [ha-xiaodu](#ha-xiaodu) | 集成 | 默认仓库 | 小度生态反向接入 |
| [ha-wuyebao](#ha-wuyebao) | 集成 | 默认仓库 | 物业宝门禁、访客、电梯 |
| [ha-jiachao](#ha-jiachao) | 集成 | 默认仓库 | 家超智能灯 |
| [ha-okp](#ha-okp) | 集成 | 默认仓库 | OKP 扫地机器人 |
| [ha-ftd-fanlight](#ha-ftd-fanlight) | 集成 | 手动 | 奋腾达风扇灯（MIoT 本地） |
| [ha-rgb-sync](#ha-rgb-sync) | 集成 | 自定义 | 全屋 RGB 同步中枢 |
| [ha-alienware](#ha-alienware) | 集成 | 默认仓库 | Alienware 灯效与温度 |
| [ha-fordpass-cn](#ha-fordpass-cn) | 集成 | 默认仓库 | 福特派 / 林肯之道中国区 |
| [ha-ai](#ha-ai) | 集成 | 默认仓库 | 一个条目接任意 OpenAI 兼容服务 |
| [ha-music-studio](#ha-music-studio) | 集成 | 默认仓库 | 频谱 / 歌词 / 队列后端 |
| [ha-ssl](#ha-ssl) | 集成 | 默认仓库 | HA 内部签发与续期证书 |
| [ha-lan-discovery-hub](#ha-lan-discovery-hub) | 集成 | 自定义 | 局域网设备台账与接入建议 |

---

# 一、卡片与前端

## ha-map-cn

![ha-map-cn 桌面布局](/img/ha-repos/map-cn.jpg)

Home Assistant 里能直接用的国内地图。高德街道 / 高德卫星 / 天地图 / 天地图卫星 / OSM 五套底图由**浏览器直连瓦片**，不经过 HA 后端、不需要代理、不需要服务器能出墙；高德的 GCJ-02 偏移在卡片内部自动纠偏。

交互是照官方 `hui-map-card` 一比一对齐的：点标记飞过去、再点开详情，人 / 设备 / 区域三个 Tab 概览，最近活动时间；移动端换成底部抽屉、双指平滑捏合，家位置和半径必须**长按**才允许拖，避免误触。

- 收录于 HACS 默认仓库，搜「China Map Card」直接装
- 仓库：[RockJesus/ha-map-cn](https://github.com/RockJesus/ha-map-cn)

## ha-music

![ha-music 液态玻璃主题](/img/ha-repos/music.webp)

为 HA 写的高颜值音乐播放器卡片。液态玻璃 / 赛博霓虹 / 极光 / 天鹅绒 / 黑白 / 日落 / 海洋**七套主题**，三种自适应布局，从封面取色生成动态氛围光。

布局跟着卡片格子自适应，不做固定形态；同一页面放多张卡片时，主题、实体、迷你播放器状态通过 localStorage 实时广播同步，不会一张亮一张暗。

- 频谱、歌词、队列由后端的 [ha-music-studio](#ha-music-studio) 供给，卡片只负责渲染
- 仓库：[RockJesus/ha-music](https://github.com/RockJesus/ha-music)

## ha-car

<img src="/img/ha-repos/car.png" alt="ha-car 爱车卡片" width="360">

给福特派 / 林肯之道做的一张「仪表台级」车辆卡片。它按这辆车的**实际能力**渲染：汽油车不会冒出充电模块，没有俯视图的车型也不会留个空框。车况一屏读完，控车按钮长按才生效（防误触），带找车罗盘、在家/外出状态、全可视化配置。

从集成 v6.7.9 起，这张卡片已经**随 [ha-fordpass-cn](#ha-fordpass-cn) 一起分发**并以 `/fordpass_cn/ha-car.js` 自动注册，装了集成就不用再单独装卡片。

- 仓库：[RockJesus/ha-car](https://github.com/RockJesus/ha-car)

## nexus-home-3d

![NEXUS Home 3D 预览](/img/ha-repos/nexus.png)

赛博朋克风的三维家宅总览：三层楼叠着放、缓慢自转，点房间里的吊灯就开灯、点窗帘就开合、点车库门就升降，右侧面板同步高亮对应实体。墙是全息玻璃，能直接看到屋里的床、沙发、灶台；灯亮时房间自发光跟着亮度走。

单文件 js（约 500KB，three.js 已打包进去），楼层 / 房间 / 尺寸 / 实体全在一份 YAML 里；不支持 WebGL 的环境自动降级成列表式控制，不会白屏。

- 仓库：[RockJesus/nexus-home-3d](https://github.com/RockJesus/nexus-home-3d)

## ha-theme-neon-grid

![Neon 主题 / 仪表盘气质](/img/ha-repos/neon-theme.jpg)

两套赛博朋克主题：**Neon Grid**（夜城青，驾驶舱气质）与 **Neon Plasma**（等离子紫，夜店氛围）。零依赖、纯 YAML 变量，不改 DOM、不注入 JS、不装额外集成，卸载即恢复默认。

两套共用同一骨架（同一套中性阶、圆角阶梯、字体与光效规则），只换主色相，所以在「资料」页里能即时切换对比；暗色为主形态，另有亮色白昼 HUD 模式。

- 仓库：[RockJesus/ha-theme-neon-grid](https://github.com/RockJesus/ha-theme-neon-grid)

## ha-neon-wallpapers

![Neon HUD 深空底纹](/img/ha-repos/wallpaper-grid.jpg)

配合上面那套主题的两张 HUD 深空底纹：`hud-grid.jpg`（夜城青）与 `hud-plasma.jpg`（等离子紫），2048×1152。放进仪表盘视图的 `background.image` 就能用，主题换色时壁纸也跟着换，不会青配紫那种打架感。

- 仓库：[RockJesus/ha-neon-wallpapers](https://github.com/RockJesus/ha-neon-wallpapers)

---

# 二、设备与车辆接入

## ha-xiaodu

![小度生态接入](/img/ha-repos/xiaodu.jpg)

把百度小度生态里的设备**反向**接进 HA：小度音箱本身、小度 APP 里绑定的所有智能家居设备（包括第三方设备）都能在 HA 里统一控制。

配置全程可视化，不用碰 YAML；同局域网的小度设备会通过 zeroconf 在「发现」里冒出来，点确认就进登录流程。登录支持百度账号密码（按真实 wappass 协议自动完成，可填 BAIDUID 提升成功率）与 BDUSS Cookie 两种。覆盖灯、开关/插座、窗帘、空调、传感器、风扇、门锁等品类。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-xiaodu](https://github.com/RockJesus/ha-xiaodu)

## ha-wuyebao

![物业门禁与电梯](/img/ha-repos/wuyebao.jpg)

把自己小区的物业宝接进 HA。这不是「一个门一个开关」的简化版：它会返回小区**全部门**（小区大门 + 各楼栋单元门，按楼栋/单元正确命名），每个门一个锁实体走 SIP 开门，还带：

- 每个门独立的**来访自动开门**开关（严格限定只对打到你自家房号的呼叫生效）
- 每个门的「最近访客」抓拍相机，以及 `wuyebao_visitor_call` 事件，方便做精确自动化
- 内置只监听 `127.0.0.1` 的 RTSP 服务器，小区门 / 单元门可实时看画面，断流自动续
- 呼叫电梯、户户通呼叫、扫码开门二维码，以及公告、报警、报修、访客码、呼叫记录等传感器

我家实际是 **27 个门、190+ 个实体**在跑。隐私上做了硬约束：访客抓拍、呼叫事件、自动开门只响应绑定的本人号码，邻居的访客永远不会被记录或开门。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-wuyebao](https://github.com/RockJesus/ha-wuyebao)

## ha-jiachao

![家超智能灯](/img/ha-repos/jiachao.jpg)

家超（JiaChao）智能灯接入：账号密码登录家超云 → 自动发现设备 → **MQTT over TLS 直连**控制开关 / 亮度 / 色温，不走云端轮询，状态回得快。

设备是联盛德 W800 方案、双色温、`dtype=LT` / `product_id=25`，这些坑都在集成里处理掉了，用户只需要填账号密码。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-jiachao](https://github.com/RockJesus/ha-jiachao)

## ha-okp

![OKP 扫地机器人](/img/ha-repos/okp.jpg)

用 OKP 云账号把 OKP / 乐帆（Lefant）扫地机器人接进 HA，不需要本地密钥、不需要第三方中转。核心是**一条 CoolKit WebSocket 长连接**：机器上报的状态 1 秒内进 HA（清扫中尤其明显），断线自动重连，连不上退回 3 分钟轮询，功能不受影响。

控制上该有的都有：开始/暂停/停止、三档吸力、清扫模式、地毯增压；回充按钮只在机型真有这条指令时才出现。另有五键手动遥控（`okp_cloud.move` 服务支持按住时长）、清扫地图 camera 实体。OKP 云单会话，所以令牌过期只做静默刷新、不自动重登，避免把你手机 App 顶掉。

- 收录于 HACS 默认仓库；同时支持 mDNS 自动发现
- 仓库：[RockJesus/ha-okp](https://github.com/RockJesus/ha-okp)

## ha-ftd-fanlight

![风扇灯](/img/ha-repos/ftd-fanlight.jpg)

奋腾达 / 米科智想的风扇灯（`ftd.light.lmpfan`，V1 WiFi 版）本地接入，走 **MIoT 局域网协议**，不依赖云端。一个设备拆出灯（亮度 + 2700K–6500K 色温）、风扇（6 档、手动/睡眠/自然风、正反转）、8 个开关（凌动、生物节律、起夜灯、指数调光、通电默认开灯等）和一个灯模式下拉（温馨 / 影院 / 阅读 / 会客 / 休闲 / 办公 / 助眠 / 唤醒）。

- 没进 HACS，按 README 手动把 `ftd_fan_light` 放进 `custom_components` 即可
- 仓库：[RockJesus/ha-ftd-fanlight](https://github.com/RockJesus/ha-ftd-fanlight)

## ha-rgb-sync

![全屋 RGB 同步](/img/ha-repos/rgb-sync.jpg)

一个「中枢」把家里所有 RGB 灯控拉到同一状态：单独控制每一盏，也能一键全屋同步。接 WLED（WiFi）、任意 HTTP/TCP/UDP 网络灯控、蓝牙 LE、Matter 灯和 MQTT 主题。

关键点是**灯效由集成自己渲染**：它算好每一帧颜色再分发下去，所以 WLED 灯带、杂牌网络灯控、蓝牙灯带看到的是同一套颜色、同一套动画，而不是各家灯效各跳各的。11 种软件灯效、场景预设、音频律动、确认提示音都在里面。

- 仓库：[RockJesus/ha-rgb-sync](https://github.com/RockJesus/ha-rgb-sync)

## ha-alienware

![Alienware 灯效](/img/ha-repos/alienware.jpg)

把 Alienware 笔记本的灯效、温度、风扇和外设状态接进 HA。数据由 macOS 端的 [AlienMAC](https://github.com/RockJesus/AlienMAC) 通过局域网 HTTP 接口提供，集成只做翻译、不碰硬件——不需要 MQTT、不需要云端，`iot_class` 是 `local_polling`。

灯区划分以 AWCC 官方 ModelResources 的灯区表为准，所以键盘分区、顶盖 logo、尾部灯条这些位置跟原厂一致。

- 收录于 HACS 默认仓库；需 AlienMAC 2.28.0+
- 仓库：[RockJesus/ha-alienware](https://github.com/RockJesus/ha-alienware)

## ha-fordpass-cn

![福特派远程控车](/img/ha-repos/fordpass.jpg)

福特派（FordPass）/ 林肯之道（Lincoln Way）**中国区**接入：远程控车、车况监控、定位追踪、预约充电，还能和 EVCC 联动做光伏余电充电。

车型覆盖是它最费工的部分——福特从锐际、锐界 L、探险者、领裕、蒙迪欧、烈马、游骑侠、F-150 猛禽、途睿欧、全顺、EVOS、电马 Mach-E、福克斯，到金牛座、翼虎、领界、撼路者；林肯从冒险家、航海家、飞行家、领航员、林肯 Z 到大陆、MKZ、MKX，实体按车型能力动态生成。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-fordpass-cn](https://github.com/RockJesus/ha-fordpass-cn)

---

# 三、基础设施

## ha-ai

![AI 条目](/img/ha-repos/ai.jpg)

一个条目，把任意 OpenAI 兼容服务接进 Home Assistant。填 Base URL 和 Key，按模型动态创建 `ai_task`、`conversation`、`stt`、`tts` 四类实体——只想要 AI 建议就只开 `ai_task`，想语音对话就再开 `conversation`。

内置 24 个预设（国内、海外、本地部署都有），目录里没有的模型可以直接手填 ID（比如智谱的免费 `glm-4-flash`）。`ai_task` 能生成文本、结构化 JSON、读图片附件、生成图像、做决策评估；对话代理可以把 HA 已公开的实体变成工具函数，让模型直接控设备。出错会说人话：余额不足、Key 无效、限流、模型不存在、超时都翻成中文原因。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-ai](https://github.com/RockJesus/ha-ai)

## ha-music-studio

![频谱桥](/img/ha-repos/music-studio.jpg)

[ha-music](#ha-music) 卡片的**后端**。它接上 Music Assistant 的实时 PCM 波形，压成 **30fps、48 个对数频段**，通过 WebSocket（`ha_music_studio/subscribe`）推给卡片；同时取当前曲目的歌词、解析 LRC 并推送同步行与当前行索引；还接管了 Music Assistant 的播放队列（有界队列窗口 + 播放/移动/删除/清空/洗牌/循环/跳转）。

它复用 HA 里已经存着的 Music Assistant 令牌，不在仓库里写任何密钥；卡片随集成一起分发，装完集成不用再单独装卡片。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-music-studio](https://github.com/RockJesus/ha-music-studio)

## ha-ssl

![证书与自动续期](/img/ha-repos/ssl.jpg)

在 Home Assistant **内部**完成 Let's Encrypt 证书签发、HTTPS 启用、自动续期，顺手把 DDNS 也接管了。走 dns-01 校验，所以不需要 80 端口、不需要加载项、也不要求宿主机能解析 DNS。

支持阿里云、DNSPod、Cloudflare 三家 DNS 服务商；续期失败会重试并在 HA 里留下明确原因，而不是某天早上你发现证书过期了。

- 收录于 HACS 默认仓库
- 仓库：[RockJesus/ha-ssl](https://github.com/RockJesus/ha-ssl)

## ha-lan-discovery-hub

![局域网设备台账](/img/ha-repos/lan-discovery.jpg)

补上官方「发现」看不见的那一块。官方发现只对「镜像里已有 manifest 的集成」生效，真正漏掉的是**你还没下载过的第三方自定义集成**——设备在网里，HA 却装作没看见。

这个集成用 mDNS、SSDP、TCP/ARP、MQTT、蓝牙、串口把局域网里的设备全扫一遍，合并成一张台账，每台设备告诉你「该用哪个集成接入」，包括你还没装的第三方集成；它自己绝不在未经确认的情况下添加任何东西。侧栏面板和通知跟随你的 HA 语言，中英双语。

- 仓库：[RockJesus/ha-lan-discovery-hub](https://github.com/RockJesus/ha-lan-discovery-hub)

---

# 怎么挑着装

- **只想让 HA 好看一点**：先装 [ha-theme-neon-grid](#ha-theme-neon-grid) + [ha-neon-wallpapers](#ha-neon-wallpapers)，再换 [ha-music](#ha-music) 或 [nexus-home-3d](#nexus-home-3d) 卡片。
- **想让 HA 多干点活**：地图换 [ha-map-cn](#ha-map-cn)，灯效统一用 [ha-rgb-sync](#ha-rgb-sync)，缺设备接入先让 [ha-lan-discovery-hub](#ha-lan-discovery-hub) 告诉你该装什么。
- **想少踩基础设施的坑**：证书交给 [ha-ssl](#ha-ssl)，AI 能力交给 [ha-ai](#ha-ai)。

HACS 默认仓库里的那些（表里标「默认仓库」的 10 个）在 HACS 里直接搜名字就能装；其余在 HACS → 自定义仓库里加一次仓库地址即可。所有仓库都欢迎提 Issue，说明你用的设备型号和 HA 版本，比「装不上」三个字有用得多。
