# Moonshot Kimi 官方数据源抓取方法（提供商专用）

> 本文件是 **Moonshot Kimi 模型**（`kimi-model-userguide.html` / `data/kimi.json`）的数据源方法。
> 通用流水线（模板/渲染/提取/校验）见 SKILL.md；其他提供商见 `references/providers/<厂商>.md`。

## 目录

- 来源优先级
- 可达性：直连可用
- 各页面内容与用途
- 关键坑：`.md` 版表格被剥空，必须解析 HTML 的 RSC payload
- 价格口径与档位映射
- 推理 / 速度档位映射（Kimi 无官方格数）
- 数据注意点

## 来源优先级

1. `https://platform.kimi.ai/docs/models` — **模型清单的唯一权威来源**：现役模型（Multi-modal Model）与弃用模型（Deprecated Models）分区及官方描述
2. `https://platform.kimi.ai/docs/pricing/chat` — **价格的唯一权威来源**：K3 / K2 系列输入、输出、缓存输入、缓存写入（5m / 1h）价，以及「哪些模型还在卖」与退役时间表
3. `https://platform.kimi.ai/docs/api/models-overview` — **参数对照**：上下文窗口、`thinking` / `reasoning_effort` / `tool_choice` / 固定采样参数约束
4. `https://platform.kimi.ai/docs/guide/kimi-k3-1-pro-quickstart` · `.../kimi-k3-quickstart` — 单模型规格：`max_completion_tokens` 默认值与上限、视觉输入限制、访问门槛
5. `https://platform.kimi.ai/docs/guide/use-kimi-vision-model` — 输入模态与格式上限（image / video，SVG 不支持）
6. `https://platform.kimi.ai/docs/pricing/batch` — Batch 折扣（标准价 60%）与支持模型
7. `https://platform.kimi.ai/docs/llms.txt` — 全站页面索引（发现新页面/新指南）

## 可达性：直连可用

实测（2026-12-07）：`platform.kimi.ai` **可直连**，无需代理。

| 通道 | 结果 |
|---|---|
| 直连 `https://platform.kimi.ai/docs/<path>`（HTML） | ✅ 200，正文内嵌在 RSC payload（含 `DocTable` 数据） |
| 直连 `https://platform.kimi.ai/docs/<path>.md`（Markdown） | ✅ 200，但**表格被剥空**（见下节） |
| `https://platform.kimi.ai/docs/llms.txt` | ✅ 200，页面索引 + 每页一句话摘要 |
| WebFetch | 未使用（直连已足够） |

## 各页面内容与用途

| 页面 | 提供的关键字段 |
|---|---|
| `models` | 现役：`kimi-k3.1-pro`、`kimi-k3.1-pro-highspeed`、`kimi-k3`；弃用：K2 三款（仅对新用户关闭，预计 2026-12 底退役）+ 15 款已 Deprecated 模型 |
| `pricing/chat` | K3 系列（1,048,576 上下文）：`kimi-k3.1-pro` $2.00/$10.00（缓存输入 $0.20、5m 写 $2.00、1h 写 $4.00）；`kimi-k3.1-pro-highspeed` $4.00/$20.00（$0.20 / $4.00 / $8.00）；`kimi-k3` $3.00/$15.00（$0.30 / $3.00 / $6.00）。K2 系列（262,144 上下文）：`kimi-k2.7-code` $0.95/$4.00（缓存 $0.19）；`kimi-k2.7-code-highspeed` $1.90/$8.00（$0.38）；`kimi-k2.6` $0.95/$4.00（$0.16） |
| `api/models-overview` | K3 系列上下文 1M、`thinking` 不支持（K3 恒定思考）、`reasoning_effort` = `low`/`high`/`max`（默认 `max`）、`tool_choice` 支持 `required`、`temperature=1.0` / `top_p=0.95` / `n=1` 固定；`kimi-k2.7-code` 256K、thinking 与 Preserved Thinking 常开、`tool_choice="required"` 报错；`kimi-k2.6` 256K、thinking 默认开可关 |
| `guide/kimi-k3-1-pro-quickstart` | 3T 级开放权重、1M 上下文、highspeed 为 2-3× 速度、`max_completion_tokens` 默认 131072 / 上限 1048576、视觉输入不支持公网 URL、旗舰模型需最低 $1 充值解锁 |
| `guide/kimi-k3-quickstart` | 2.8T 参数、首个 3T 级开源模型、KDA 混合线性注意力 + Attention Residuals、原生视觉理解、1M 上下文 |
| `guide/use-kimi-vision-model` | `kimi-k3.1-pro` 与 `kimi-k3` 支持 text / image / video 输入；图片格式 jpeg/png/gif/webp/bmp/heic/heif，**SVG 不支持**；视频 mp4/mpeg/mov/avi/x-flv/mpg/webm/wmv/3gpp；建议图片 ≤4K、视频 ≤FHD |
| `pricing/batch` | Batch API 推理为标准价 **60%**；`kimi-k3.1-pro` 与 `kimi-k3` 支持；缓存命中为 best-effort 不保证 |

## 关键坑：`.md` 版表格被剥空，必须解析 HTML 的 RSC payload

`platform.kimi.ai` 的文档站是 Mintlify + React Server Components：

- **`.md` 版本里自定义表格组件 `DocTable` 会被渲染成空壳**：

  ```html
  <table>
    <thead>
      <tr />
    </thead>
    <tbody />
  </table>
  ```

  因此 `pricing/chat` 与 `pricing/batch` 的**价格数值在 md 里完全拿不到**（`models` 与 `api/models-overview` 用的是普通 Markdown 管道表，md 版完整）。

- **HTML 版本**的页面里同样没有 `<table>` 标签（表格由客户端组件渲染），但**数据完整内嵌在 RSC payload** 中，形如：

  ```js
  _jsx(DocTable,{className:`doc-table-bordered`,corner:{top:`Model`,bottom:`Name`},
    groups:[{title:`Base tokens`,span:2},{title:`Prompt caching`,span:3}],
    columns:[{title:`Model`,width:`25%`},{title:`Input`,...},...],
    rows:[[_jsx(_components.a,{href:`/guide/kimi-k3-1-pro-quickstart`,children:`kimi-k3.1-pro`}),
           `$2.00 / MTok`,`$10.00 / MTok`,`$0.20 / MTok`,`$2.00 / MTok`,`$4.00 / MTok`], ...]})
  ```

  解析要点：
  - 单元格可能是**反引号字符串**（价格，格式统一为 `` `$X.XX / MTok` ``）或 **JSX 元素**（模型 ID 多为 `_jsx(_components.a,{href:...,children:`<id>`})`，取 `children:` 的值；表头 `title` 可能是 `_jsx(Tooltip,{tip:...,children:`Cached Input`})`）
  - 一个页面可能有多张 `DocTable`（K3 一张、K2 一张），按出现顺序逐张解析
  - `groups` 只影响表头分组（Base tokens / Prompt caching），解析时可忽略

`scripts/kimi/fetch_docs.py` 已内置 `parse_doc_table()` 处理上述结构，输出 `columns` + 纯文本 `rows`。

## 价格口径与档位映射

价格为 **USD / 1M tokens**（MTok = 1,000,000 tokens），映射到页面 6 档阶梯条（以**输入价**定档，同 `references/page-style.md` 默认区间）：

| 档位 | 格数 | 输入价区间 | Kimi 示例 |
|---|---|---|---|
| 较贵 | 4 | $2-10 | `kimi-k3.1-pro` $2.00、`kimi-k3.1-pro-highspeed` $4.00、`kimi-k3` $3.00 |
| 适中 | 3 | $0.5-2 | `kimi-k2.7-code` $0.95、`kimi-k2.7-code-highspeed` $1.90、`kimi-k2.6` $0.95 |

补充口径：

- **上下文缓存自动开启**（默认 TTL 5m）：命中按「Cached Input」价计费；写入按 TTL 分 5m / 1h 两档单独计费（K2 系列只有 Cached Input，无写入分档）
- **Batch API**：`kimi-k3.1-pro` / `kimi-k3` 支持，按标准价 60% 计费
- 价格均不含税（官方注明按司法辖区在结算时计算）

## 推理 / 速度档位映射（Kimi 无官方格数）

Kimi 官方**不提供** OpenAI/Gemini 式的 Intelligence / Reasoning / Speed 图标格数。推理/速度两列为**编辑性估计**，依据官方定位描述映射（与 Anthropic / Gemini providers 文档口径一致）：

- **推理**：`kimi-k3.1-pro` / `kimi-k3.1-pro-highspeed` = 5（官方称「most capable flagship to date」，`reasoning_effort` 默认 `max`，Terminal-Bench 4.0 65.7%）；`kimi-k3` = 4（上一代旗舰，Kimi Code Bench 3.0 Long-horizon 55.95% vs K3.1 Pro 61.2%）；`kimi-k2.7-code` = 4（thinking 与 Preserved Thinking 常开）；`kimi-k2.6` = 3（thinking 可关）
- **速度**：`kimi-k3.1-pro-highspeed` = 5（官方明确 2-3× 速度）；`kimi-k2.7-code-highspeed` = 4；`kimi-k3.1-pro` / `kimi-k3` = 3；`kimi-k2.7-code` / `kimi-k2.6` = 3
- **模态**：K3 三款均支持 text / image / video 输入（图例经 `legend_overrides.modalities = ["text","image","video"]` 收窄）；K2 系列为纯文本

## 数据注意点

- **K3 系列 thinking 不可关闭**：K3 恒定思考 + Preserved Thinking，深度只能通过 `reasoning_effort`（`low`/`high`/`max`，默认 `max`）调节；切换 effort 会使前缀缓存失效，官方建议会话开始前定档
- **K3 采样参数固定**：`temperature=1.0`、`top_p=0.95`、`n=1`、`presence_penalty=0`、`frequency_penalty=0` 不可改，传其它值直接报错
- **输出上限**：`max_completion_tokens` 默认 131072（128K），最高可设 1048576（1M）；K2 系列官方未公布上限，页面置「—」
- **视觉输入限制**：不支持公网图片 URL，必须 base64 或 `ms://<file-id>`；`content` 必须是对象数组；SVG 不支持（需把源码作为文本传入）
- **K2 退役时间表**：2026-10-31 起 K2 系列对新注册用户不可用（存量用户不受影响），官方计划 **2026 年 12 月底**全部退役；迁移目标 `kimi-k3.1-pro`
- **已弃用模型无退役日期与替代方案**：`models` 页 Deprecated Models 区只标 `Deprecated`（K2 三款另附「预计 2026 年 12 月底退役」），未给具体日期与一对一替代，页面替代列统一指向 `kimi-k3.1-pro` 并在说明列注明「官方未公布」
- **访问门槛**：`kimi-k3.1-pro` 为旗舰模型，需成功充值（最低 $1）后解锁；累计充值额决定账号等级与限流（并发 / RPM / TPM / TPD）
- **命名口径**：官方模型 ID 全小写连字符（`kimi-k3.1-pro` 含小数点版本号），旧代为 `moonshot-v1-*` 前缀；API base URL 为 `https://api.moonshot.ai/v1`（OpenAI SDK 兼容）
