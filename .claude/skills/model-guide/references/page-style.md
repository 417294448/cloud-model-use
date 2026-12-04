# 页面设计体系规范（「纸本图鉴」视觉，聚合页与独立页共用）

**样式唯一事实源：`assets/shared.css.part`**——配色 token、字体、刊头、区块、表格、标签色系、图例都在这里，渲染时由 `render_guide.py`（独立页）与 `render_index.py`（聚合页）内联到各自模板的 `{{SHARED_CSS}}`。改这一个文件，`index.html` 与 10 个独立页同时生效；两个模板只保留各自布局（聚合页：顶栏 + 侧栏 + 搜索；独立页：顶栏锚点导航 + 单列版面）。本文件是结构化速查，具体数值以 `shared.css.part` 为准。

## 目录

- 设计基调与色彩分层
- 字体与图标系统
- 页面骨架
- 核心组件规范
- 数据档位映射表（推理 / 速度 / 价格 / 定位 / 徽章）
- 展示约定

## 设计基调与色彩分层

暖白纸面（`--paper #f5f4ef`）+ 白色卡片（`--surface`）+ 墨色正文（`--ink / --ink-2 / --ink-3` 三级灰阶）+ 极淡纸面颗粒；暗色主题同一套 token 的暗色取值（`[data-theme="dark"]`，localStorage `model-guide-theme` 两类页面互通）。

色彩严格分三层，**新增样式不得越层**：

| 层 | 用色 | 用在哪 |
|---|---|---|
| 外壳 | 墨色灰阶 | 顶栏、侧栏、刊头、卡片、表格结构、区块图标、厂商 logo（单色，选中态墨底白标） |
| 交互 | 单一强调色 `--accent`（青灰） | 焦点框、链接、搜索聚焦、跳转高亮、同步状态点——只表示「可点 / 有反馈」 |
| 语义 | 7 个矿物色 token（`--{moss,teal,ochre,clay,rust,indigo,slate}-{fg,bg,bd}`） | 只用于标签：徽章、定位、速度两端、生命周期、数据里的特性 tag |

矿物色同明度、低彩度，仅色相不同；每个色有 文字 / 浅底 / 描边 三个值，标签统一「浅底 + 同色描边 + 深色字」。**不按厂商上色**；红色（rust）只表示弃用 / 退役 / 最慢。

## 字体与图标系统

- Google Fonts：Instrument Serif（刊头与区块标题）+ Noto Serif SC（中文标题）、Instrument Sans + Noto Sans SC（正文）、JetBrains Mono（模型 ID / 数字 / eyebrow）
- 图标：内联 SVG sprite（`<symbol id="i-*">` + `<use href="#i-*">`），定义在 `guide.template.html`，`render_index.py` 从中抽取复用；厂商 logo 来自 `assets/site.json`（独立页渲染为 `#i-brand`，聚合页为 `#i-brand-<厂商>`）
- **不用 emoji 做信息载体**——所有模态/等级/类型一律 SVG 图标

## 页面骨架

独立页（`guide.template.html`）：

```
<header class="gbar">     站点标识（链回聚合页对应厂商）+ 锚点导航（胶囊式，滚动跟随 .active，
                          无 JS 时 :has(:target) 兜底，由渲染器生成）+ 完整指南 / 明暗 / 中·EN
<main class="page">
  <section class="mast">  墨色 logo 徽标 + .hero-eyebrow + <h1> + .hero-desc + .stat-strip（类名供 extract_guide_data.py 反向提取，勿改）
  <section id="legend">   图例
  <section class="sec">…  快速选型 / 命名规律 / 各模型表 / 弃用表 / 能力矩阵
  <footer class="footer"> 标题 · 最后更新 / 命名规则 / 数据来源
```

聚合页骨架见 `index.template.html` 与 SKILL.md「接入 index.html 聚合页」。

## 核心组件规范

| 组件 | 类名 | 说明 |
|---|---|---|
| 刊头 | `.mast` | 白卡 + 右侧淡点阵 + 巨型 logo 水印（4.5% 透明度）+ 墨底 logo 徽标 + 统计 |
| 区块标题 | `.sec-head` | 32px 描边图标方块 + 衬线标题 + 计数 + 渐隐细线 |
| 药丸标签 | `.tag` + `.t-teal/.t-green/.t-amber/.t-orange/.t-red` | 22px 等高；t-* 映射到矿物色（green→moss、teal→teal、amber→ochre、orange→clay、red→rust） |
| 定位 | `.tier-tag` + `.t-flag/.t-bal/.t-bud` | 浅底胶囊，色 + 形双编码（见「定位」） |
| 微型徽章 | `.badge` + `.b-new/.b-rec/.b-pro/.b-prev/.b-oss/.b-dep` | 浅底 + 同色描边 + 深色字（见「徽章」） |
| 模型 ID | `.model-id` | JetBrains Mono 12.5px 600 墨色；弃用表中降为 ink-2 |
| 上下文数值 | `.ctx` / `.ctx.hi` | mono；≥1M 用 .hi 加粗（不着色） |
| 表格 | `.table-panel > table` | 白卡、首列横向吸附、行 hover 灰底 + 左侧墨色竖条、横向可滚时右缘阴影 |
| 说明列 | `td.mdesc` | 可换行、12.5px ink-2，内嵌参数名用 `.mono-dim` |
| 等级点阵 | `.dots > i`（i.on 实心） | 推理等级，墨色 |
| 语言切换器 | `.lang-switch` + `.lang-opt`（.on 墨底） | 独立页顶栏右侧 中/EN 静态互链 |
| 侧栏收起按钮 | `.rail-btn`（`#railBtn`，位于 `.side-tools`） | 仅聚合页宽屏（>1024px）：放在侧栏顶部，展开时靠右、图标轨时居中（图标水平翻转），**不占用顶栏 logo 位置** |
| 抽屉汉堡按钮 | `.menu-btn`（`#menuBtn`） | 仅聚合页窄屏（≤1024px）：留在顶栏最左，打开/关闭侧栏抽屉；宽屏下隐藏 |

## 数据档位映射表

### 推理（5 档，与官方 Reasoning 图标格数 1:1）

| 档位 | 点阵 | 官方等级 | tag 类（渲染器输出） |
|---|---|---|---|
| 最强 | ●●●●● | Highest（5格） | t-teal |
| 深度 | ●●●●○ | Higher（4格） | t-teal |
| 标准 | ●●●○○ | High（3格） | t-teal |
| 基础 | ●●○○○ | Average（2格） | t-teal |
| 快速 | ●○○○○ | Low（1格）/ 无推理 | 默认灰 |

**关键**：官方详情页标 **Intelligence**（而非 Reasoning）的模型是非推理模型（如 gpt-4.1、gpt-4o 系列），一律归"快速"档、不给推理点，无论其 Intelligence 是几格。

### 速度（5 档）

| 档位 | 官方 Speed | tag 类 → 展示色 |
|---|---|---|
| 极速 | Very fast（5格） | t-green → 苔绿（加粗） |
| 快速 | Fast（4格） | t-teal → 苔绿 |
| 标准 | Medium（3格） | 默认 → 中性灰 |
| 较慢 | Slow（2格） | t-amber → 陶土 |
| 很慢 | Slowest（1格） | t-red → 锈红 |

### 价格（6 档，USD / 1M tokens，按输入价定档）

**符号：阶梯信号条**（`.bars`，一格一档、高度递增、实心=墨色、空槽=灰）——与推理点阵区分开，每个维度一种视觉语言。tag 类仍由渲染器输出，但展示层统一为墨色：档位已由格数（长度）编码，再着色只会让整列同色。

| 档位 | 阶梯条 | 输入价区间 | tag 类 |
|---|---|---|---|
| 天价 | ▁▂▃▄▅▆（6 格） | $100+ | t-red |
| 昂贵 | ▁▂▃▄▅（5 格） | $10-100 | t-orange |
| 较贵 | ▁▂▃▄（4 格） | $2-10 | t-amber |
| 适中 | ▁▂▃（3 格） | $0.5-2 | 默认 |
| 实惠 | ▁▂（2 格） | $0.1-0.5 | t-green |
| 白菜价 | ▁（1 格） | <$0.1 | t-teal |

输出价通常 4-5 倍于输入价，定档以输入价为准；图例中标注输入/输出双区间。渲染 HTML：`<span class="bars"><i class="on"></i>…</span>`，格数由 `render_guide.py` 的 `PRICE_TIERS` 决定。

（历史版本曾用 `$$$$$`→`¢` 的 $ 数量符号，因"3/4/5 个 $ 需逐个数、¢ 风格突变、与仪表美学不统一"已弃用；提取器仍兼容解析旧符号。）

### 定位（3 档）

旗舰（`t-flag`，赭 ochre · 实心圆 ●）/ 均衡（`t-bal`，青 teal · 半实心 ◐）/ 经济（`t-bud`，苔绿 moss · 空心 ○）——色 + 形双编码，色盲与打印下仍可区分。判断依据：同代旗舰版/pro 版 = 旗舰；mini/标准版 = 均衡；nano/轻量版 = 经济。

**展示形式：浅底胶囊**——`<span class="tier-tag t-flag">旗舰</span>`，形状圆点 + 着色文字 + 同色浅底。相邻的价格列已改为无框墨色阶梯条，不再有同色相撞问题：价格=格数、定位=色+形、模态=图标、推理=点阵、速度=闪电（两端着色），五个维度各占一种视觉通道。

**列顺序约定：定位列在价格列前面**（`模型 ID | 定位 | 价格 | …`）——先看模型是什么档次，再看多少钱，符合选型阅读动线。仅对同时含这两列的表（frontier/codex/reasoning/media/legacy）；无定位列的表（audio/oss/embed 等）价格列保持原位。

### 徽章（6 种，浅底 + 同色描边 + 深色字）

| 徽章 | 类名 | 矿物色 | 语义 |
|---|---|---|---|
| NEW | `.b-new` | 青 teal | 新发布 |
| 推荐 / GA / 正式版 | `.b-rec` | 苔绿 moss | 官方推荐/已转正 |
| PRO | `.b-pro` | 赭 ochre | 增强版 |
| 预览 | `.b-prev` | 石板 slate | 预览/试用中 |
| 开源 | `.b-oss` | 靛 indigo | 开源模型 |
| 弃用 | `.b-dep` | 锈红 rust | 已弃用（弃用表内隐藏，避免与生命周期列重复） |

徽章构成"状态色板"：苔绿=推荐、青=新、靛=开源、赭=PRO、石板=预览、锈红=弃用，扫一眼即可读出模型状态。

（色值均取自 `shared.css.part` 的矿物色 token，不新造颜色。）

## 展示约定

- **模态列用纯图标**：`<span class="tag mod-ico" title="文本"><svg class="ic"><use href="#i-text"/></svg></span>`——图标 + title 悬停提示，`cursor: help`；图例区保留"图标+文字"对照（它是符号说明书）
- **推理列** = 脑图标 + 5 点点阵 + 档位文字（见上映射）
- **速度列** = 闪电图标 + 档位文字（快=苔绿、标准=灰、慢=陶土/锈红，两端着色）
- **token 三段式**：上下文 | 输入 | 输出 三列（如 `1.05M | 922K | 128K`），与官方 Context Window / Max Input / Max Output 口径对齐
- **价格列** = 纯墨色阶梯信号条 + title 档名（格数独立编码档位，文字为冗余故移入悬停提示；图例区保留"条+名+区间"对照）
- **推理列** = 脑图标 + 5 点点阵 + 档位文字（档位只能靠点数区分，文字是唯一免"数点"通道，**不可移除**）
- **类型流向**（音频表）= 输入图标 → 输出图标 + 文字（如 mic → text "语音转文字"）
