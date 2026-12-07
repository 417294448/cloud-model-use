# MiniMax 官方数据源抓取方法（提供商专用）

> 本文件是 **MiniMax 模型**（`minimax-model-userguide.html` / `data/minimax.json`）的数据源方法。
> 通用流水线（模板/渲染/提取/校验）见 SKILL.md；其他提供商见 `references/providers/<厂商>.md`。

## 目录

- 来源优先级
- 可达性：直连可用（与 Kimi 相反，`.md` 版表格完整）
- 各页面内容与用途
- 关键坑：视频 / 图片 / 单张费用表是内嵌 HTML `<table>`（含 `rowSpan`）
- 价格口径：人民币 + 多计价单位（**不用 6 档 USD 阶梯条**）
- 推理 / 速度档位映射（MiniMax 无官方格数）
- 数据注意点

## 来源优先级

1. `https://platform.minimax.cn/docs/pricing/overview` — **价格的唯一权威来源**：语言 / 视频 / 图片 / 语音 / 工具 / 资源包全部单价，以及计费口径与常见问题
2. `https://platform.minimax.cn/docs/faq/models` — **模型清单的唯一权威来源**：「可用模型」（含仍在售的历史代）与「历史模型」（已下线）两区 + M2.5 / M2.7 下线通知
3. `https://platform.minimax.cn/docs/guides/models-intro` — 模型定位介绍（语言 / 视频 / 图片 / 语音四类，现役 + 历史折叠区）
4. `https://platform.minimax.cn/docs/guides/text-generation` — **语言模型规格**：上下文窗口、`effort` 思考深度档位、深度思考不可关闭、思考内容返回字段、协议对照
5. `https://platform.minimax.cn/docs/llms.txt` — 全站页面索引（163 行；页面链接指向国际站 `platform.minimaxi.com`）

## 可达性：直连可用（与 Kimi 相反，`.md` 版表格完整）

实测（2026-12-07）：`platform.minimax.cn` **可直连**，无需代理。

| 通道 | 结果 |
|---|---|
| 直连 `https://platform.minimax.cn/docs/<path>.md` | ✅ 200，**表格完整**（Markdown 管道表 + 内嵌 HTML `<table>` 都在） |
| 直连 `https://platform.minimax.cn/docs/<path>`（HTML） | ✅ 200（`pricing/overview` 313KB、`guides/models-intro` 181KB） |
| `https://platform.minimax.cn/docs/llms.txt` | ✅ 200，163 行页面索引 |
| WebFetch | 未使用（直连已足够） |

与 Kimi 的关键差异：Kimi 的 `.md` 版 `DocTable` 被剥空、必须解析 HTML 的 RSC payload；**MiniMax 的 `.md` 版表格是完整的**，直接解析 md 即可拿到全部价格与规格。

## 各页面内容与用途

| 页面 | 提供的关键字段 |
|---|---|
| `pricing/overview` | 语言模型（元/百万 tokens）：`MiniMax-M4` 5.00 / 20.00 / 缓存 0.30；`MiniMax-M3.1-Flash` 1.00 / 4.00 / 0.10；历史 `MiniMax-M3` 永久五折 ≤512k 2.10 / 8.40 / 0.42、>512k 4.20 / 16.80 / 0.84，优先服务 1.5×。视频（每秒）：`MiniMax-H3` 2K ¥0.80 / 768P ¥0.50；`MiniMax-H3-Highspeed` 768P ¥0.40 / 480P ¥0.26；`MiniMax-H3-Lite` 768P ¥0.26 / 480P ¥0.16；`MiniMax-H3-Max` 768P ¥0.50（输入视频 ¥0.97）/ 480P ¥0.33（¥0.37）；`MiniMax-H3-Regeneration` ¥0.30；`MiniMax-H3-Context-IR` ¥5.80 / ¥23.00 每百万 tokens。图片（元/百万 tokens）：`MiniMax-H3-Image` 15 / 10 / 25、`MiniMax-H3-Image-Highspeed` 15 / 20 / 50，4K 限时 5 折，`H3-Image-Context-IR` ¥15，`image-01` / `image-01-live` ¥0.025/张。语音：`speech-2.8-hd` ¥3.50/万字符、`speech-2.8-turbo` ¥2.00/万字符，ASR ¥2.50/小时，音色设计 / 快速复刻 ¥9.90/音色。工具：`web_search` ¥0.03/次、`API-vlm` ¥0.025/次。语音资源包 HD / Turbo 三档 |
| `faq/models` | 可用：语言 `MiniMax-M4` / `MiniMax-M3.1-Flash` / `MiniMax-M3`；视频 `MiniMax-H3` / `MiniMax-Hailuo-2.3` / `MiniMax-Hailuo-2.3-Fast` / `MiniMax-Hailuo-02`；图片 `MiniMax-H3-Image` / `image-01` / `image-01-live`；语音 `speech-2.8-hd` / `-turbo`、`speech-2.6-hd` / `-turbo`、`speech-02-hd` / `-turbo`。已下线：`MiniMax-M2.7(-highspeed)` / `M2.5(-highspeed)` / `M2.1(-highspeed)` / `M2` / `M2-her`、`music-3.0` / `music-2.6` / `music-cover` 及各自 `-free`、`Music-2.5+` / `Music-2.5` / `Music-2.0` |
| `guides/models-intro` | 四类模型的官方定位描述（现役 + 「历史模型」折叠区） |
| `guides/text-generation` | 三款语言模型上下文均 1,000,000；M4 为 2.74T 总参数 / 单 Token 激活 66B 原生多模态；`MiniMax-M4` 与 `MiniMax-M3.1-Flash` 的 `effort` 可取 `low`/`medium`/`high`/`xhigh`/`max`（默认 `max`），`MiniMax-M3` 不支持调节；深度思考默认开启且不可关闭（`thinking.type=disabled` / `effort=none` → 400）；思考内容在 OpenAI 兼容协议下走 `reasoning_content`；支持 thinking 块与 interleaved thinking |

## 关键坑：视频 / 图片 / 单张费用表是内嵌 HTML `<table>`（含 `rowSpan`）

`pricing/overview.md` 里的表格有两种形态：

1. **Markdown 管道表**（语言模型、视频再生成、Context-IR、图片生成单价、语音、工具、资源包）——`parse_md_tables()` 直接解析
2. **内嵌 HTML `<table>`**（H3 系列旗舰 / 扩展模型的多分辨率单价表、图片「单张生成费用参考」表）——带 `rowSpan="2"`（一个模型跨两行分辨率）与 `<br>` / `\` 换行，**必须用 HTML table 解析器并展开 `rowSpan` / `colSpan`**

`scripts/minimax/fetch_docs.py` 内置 `parse_html_tables()`（标准库 `html.parser`），按 `rowSpan` / `colSpan` 展开为规整二维表；`--json` 会把 md 表与 HTML 表一起写入 `<slug>.tables.json`。

## 价格口径：人民币 + 多计价单位（不用 6 档 USD 阶梯条）

- 计价货币为**人民币（元）**，不是 USD；`references/page-style.md` 的 6 档阶梯条按 USD 输入价定档，**不适用于 MiniMax**
- 页面价格列统一使用 `price` 单元格的 `{"raw": "<span class=\"mono-dim\">…</span>"}` 逃生口直显官方单价，不做档位映射、不做汇率换算（官方未提供汇率）
- 计价单位多样，务必在说明列写清单位：
  - 语言 / 图片 / Context-IR：**元 / 百万 tokens**（图片区分文本输入 / 图片输入 / 图片输出三项）
  - 视频：**元 / 秒**（输出视频与输入视频分别计费）+ **元 / 张**（输入图片超出免费额度后）
  - 语音 TTS：**元 / 万字符**（1 汉字 = 2 字符）；ASR：**元 / 小时**；音色：**元 / 音色**
  - 工具：**元 / 次**
- 免费额度与折扣：视频输入图片每次任务前 5 张免费（`MiniMax-H3-Max` 前 2 张）；音频输入免费；4K 生图（宽×高 ≥ 1660 万像素）整次请求限时 5 折；`MiniMax-M3` 永久五折；优先服务（`service_tier=priority`）按标准价 1.5×
- 语音资源包：HD 三档 ¥630 / ¥5,950 / ¥56,000，Turbo 三档 ¥360 / ¥3,400 / ¥32,000；有效期 1 月 / 3 月 / 1 年，余量到期清零

## 推理 / 速度档位映射（MiniMax 无官方格数）

MiniMax 官方**不提供** OpenAI/Gemini 式的 Intelligence / Reasoning / Speed 图标格数。语言模型主表的推理 / 速度两列为**编辑性估计**（与 Anthropic / Kimi 页口径一致）：

- **推理**：`MiniMax-M4` = 5（官方称「迄今最智能」，`effort` 默认 `max`、思考不可关闭）；`MiniMax-M3.1-Flash` = 4（Frontier Coding，`effort` 可调）；`MiniMax-M3` = 3（上一代，不支持调节思考深度）
- **速度**：`MiniMax-M3.1-Flash` = 4（Flash 定位）；`MiniMax-M4` = 3；`MiniMax-M3` = 3
- **模态**：三款语言模型均为原生多模态（text + image 输入）；视频 / 图片 / 语音模型按各自输出模态标注（video / image / audio）
- 视频 / 图片 / 语音表**不使用** ctx / reasoning / speed 列（这些维度对生成模型不适用），改用「规格」列写分辨率 / 时长 / 计费单位

## 数据注意点

- **深度思考不可关闭**：M4 / M3.1-Flash 默认开启思考，传 `thinking: {"type": "disabled"}` 或 `effort: "none"` 直接返回 400（`model "MiniMax-M4" requires adaptive thinking`）；要省耗时与 token 只能调低 `effort`
- **思考深度字段按协议不同**：Anthropic 兼容 `output_config.effort`（思考走 `thinking` 内容块）、OpenAI 兼容 `reasoning_effort`（走 `reasoning_content`）、OpenAI Responses `reasoning.effort`（走 `type: "reasoning"` 输出项）
- **输出上限官方未公布**：文档示例用 `max_tokens: 4096`，未给最大上限 → 页面输出列置「—」并注明未公布
- **口径差异（重要）**：`guides/models-intro` 把 `MiniMax-M3` / `MiniMax-Hailuo-2.3` / `image-01` / `speech-2.6` 等放在「历史模型」折叠区，而 `faq/models` 仍列为「可用模型」、`pricing/overview` 给出在售价 → 页面分「现役主表」与「存量 / 历史」两层，并在说明列注明该差异
- **下线时间表**：M2.5 / M2.7 系列 2026-10-19 停止向新用户开放、2026-11-18 正式下线；M Plan / Token Plan 请求自 2026-10-19 统一路由至 `M3.1 Flash`（原模型名保留为兼容入口）；音乐模型 2026-08-20 下线，历史付费用户可继续调用
- **模型 ID 大小写混用**：官方写作 `MiniMax-M4` / `MiniMax-H3-Image`（首字母大写）与 `speech-2.8-hd` / `image-01` / `music-3.0`（全小写），页面与校验脚本一律按官方原样保留
- **Token 与字符比**：官方估算 1600 中文字符约消耗 1000 tokens；语音计费 1 汉字 = 2 字符
- **国际站差异**：页面链接与 `llms.txt` 索引指向 `platform.minimaxi.com`（国际站），国内站为 `platform.minimax.cn`；本页面数据统一取自 `.cn`（人民币计价）
