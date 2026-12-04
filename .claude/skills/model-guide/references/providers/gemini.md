# Google Gemini 官方数据源抓取方法（提供商专用）

> 本文件是 **Google Gemini 模型**（`gemini-model-userguide.html` / `data/gemini.json`）的数据源方法。
> 通用流水线（模板/渲染/提取/校验）见 SKILL.md；其他提供商见 `references/providers/<厂商>.md`。

核心结论：**2026-12-04 实测 ai.google.dev 已可直连（models/pricing/deprecations 与模型详情页均 200），优先直连**；历史通道经验（2026-08/09：直连超时、allorigins 520/522 间歇可用、`proxy.cors.sh` 可用）仅作回退预案。`scripts/gemini/fetch_docs.py` 仍保留多代理轮询。

## 目录

- 来源优先级
- 可达性：Google 文档的代理通道
- 快照新鲜度与遗漏复盘（2026-11-30）
- 各页面内容与用途
- 价格口径与档位映射
- 数据注意点

## 来源优先级

1. `ai.google.dev/gemini-api/docs/models` — **模型清单的权威来源**：全部端点、Stable/Preview 状态、Shut down 标记（页面底部标注 Last updated 日期）
2. `ai.google.dev/gemini-api/docs/pricing` — **价格的权威来源**：Free/Paid Tier、Standard/Batch/Flex/Priority 四档计费、促销价与生效日期、Grounding 费率
3. `ai.google.dev/gemini-api/docs/deprecations` — **关停计划的权威来源**：每个模型的弃用公告日期、关停日期（最早可能日期）、官方推荐替代；已关停模型灰底标注
4. `aistudio.google.com/docs/pricing` — **AI Studio 定价页**：与 docs pricing 交叉核对（新版模型常先在此可见）；沙箱直连可能不可达，需浏览器/WebFetch 加缓存破坏参数
5. Google 官方发布博客（`blog.google/.../gemini-models/*`）— **新模型首发来源**：如 Gemini 4 Carbon（2026-11-10）、Hydrogen（2026-11-12）、Neon（2026-11-18）均先于模型清单页更新；模型清单页滞后时以发布博客 + AI Studio 定价页补录

> **新模型发现规则**：模型清单页仍是主来源，但必须与 AI Studio 定价页和发布博客交叉核对；三者任一出现新模型即视为官方新增，不能因 models 页未列出就判定“无变更”。

## 可达性：Google 文档的代理通道

实测结果（2026-08-29）：

| 通道 | 结果 |
|---|---|
| 直连 curl | 超时（网络阻断） |
| api.allorigins.win | 520/522（Google 源站对该代理不可达，重试 15 次均失败） |
| api.codetabs.com | 522 |
| web.archive.org（直连/经代理） | 超时 / 522 |
| r.jina.ai | 500 |
| api.cors.lol | 429 限流 |
| **proxy.cors.sh** | ✅ **200 可用**（models 147KB / pricing 240KB / deprecations 115KB） |
| corsproxy.org | ✅ 200 可用（备用通道） |

公共代理均有**速率限制**（连续调用几次后会限流），`scripts/gemini/fetch_docs.py` 已固化**多代理轮询重试**机制（cors.sh → corsproxy.org → allorigins 循环，最多 6 次）。备用方案：若全部失效，`GET https://generativelanguage.googleapis.com/v1beta/models`（需 API key）可列模型清单。

**备用通道（2026-08-30 实测）**：代理通道可能**全部失效**（cors.sh 400/302、corsproxy.org 广告页、corsproxy.io 401、allorigins 522，`fetch_docs.py` 输出为广告垃圾页需弃用），此时可用 IDE 的 **WebFetch 工具直连 `ai.google.dev/gemini-api/docs/{models,pricing,deprecations}?v=fresh1`**（必须加 `?v=fresh1` 缓存破坏参数，否则会返回数月前旧快照；实测直连成功，三页均含 Last updated 日期），再按本文件解析规则人工解析，并运行 `verify_models.py` 兜底。

**直连恢复（2026-12-04 实测）**：`ai.google.dev` 三页 **可直接 curl（200）**：models 98KB、pricing 183KB、deprecations 89KB；模型详情页 `https://ai.google.dev/gemini-api/docs/models/<model-id>` 亦全部 200（注意路径在 `/gemini-api/docs/models/` 下，`/docs/models/` 会 404）。HTML 为服务端渲染，可直接用 `fetch_docs.py` 的 `to_text()` 规则转文本；`WebFetch` 工具本轮被域名安全策略拦截，curl 直连作为首选通道，代理/WebFetch 仅作回退。

**allorigins 间歇可用（2026-09-01 实测）**：`api.allorigins.win` 对 `ai.google.dev` 的成功率约为 **1/9**（其余返回 520/522/16 字节），但**高重试可以拿到全部三页**——models 147KB、pricing 240KB、deprecations 115KB 均成功。抓取时用**间隔 8 秒 + 最多 20 次重试**的脚本（见 SKILL.md 工作流 B 说明），判定成功标准是 HTTP 200 且 size > 100KB（防止限流页/广告页误判）；`corsproxy.org` 本轮对 Google 源站返回 VPN 广告页（92KB），`proxy.cors.sh` 302，均不可用。

**allorigins 关键用法（2026-09-22 实测，必读）**：`api.allorigins.win/raw?url=` 的 **url 参数必须对目标 URL 整体 URL-encode**（`urllib.parse.quote(url, safe='')`）——不编码时直接 522，编码后首次或数次重试即 200。实测 models 页 151KB（try2 成功）、pricing 页 243KB（给目标追加 `?v=1` 换缓存键后在 try2 成功）。脚本内建议：目标 URL 池轮换（`pricing` / `pricing?v=1` / `pricing?hl=en`）+ 编码 + 间隔 5-6 秒重试 80 次内必成。**WebFetch 回退亦需加缓存破坏参数**（`?v=fresh1`）——不加会返回数月前的旧快照（曾返回 2026-06 版本）；加了即返回当日最新（可与页面 `Last updated` 核对）。

**r.jina.ai 通道可用（2026-10-14 实测，当前最稳回退）**：当 cors.sh / corsproxy.org / allorigins 全部失效时，`https://r.jina.ai/https://ai.google.dev/gemini-api/docs/<page>` 直连返回 Markdown 正文（含页面底部 `Last updated` 日期与全部表格），无需 API key。本轮即经此通道拿到 models（27KB，Last updated 2026-10-13）/ pricing（80KB）/ deprecations（19KB），比公共代理稳定。

## 快照新鲜度与遗漏复盘（2026-11-30）

**事故**：2026-11-30 核对时发现 `data/gemini.json` 只有 `gemini-4-argon`，漏掉 11-10 / 11-12 / 11-18 发布的 `gemini-4-carbon` / `gemini-4-hydrogen` / `gemini-4-neon`。复抓 models 页显示页脚 `Last updated 2026-10-28 UTC`——公共代理返回了一个月前的旧快照；2026-11-27 的更新也据此错误记录为“Gemini 4 无新增”。

**根因**：
1. `fetch_docs.py` 只校验体积 >30KB，不校验页面 `Last updated`，旧快照被当作成功结果。
2. 手工 WebFetch 回退未加 `?v=fresh1` 缓存破坏参数（本文件此前已记录该坑）。
3. 来源只覆盖 ai.google.dev 三页，未纳入 AI Studio 定价页与发布博客；新模型首发常早于 models 页。
4. 没有官方模型 ID 与 data JSON 的自动差集校验，人工目测旧页必然漏。

**已固化的防护**：
- `fetch_docs.py` 每次请求自动追加 `v=fresh<时间戳>`；`models` / `pricing` 会解析 `Last updated`，超过 `--max-age-days`（默认 7 天）的旧快照或缺少 `Last updated` 的广告/错误页直接拒绝并换代理重试；`--allow-stale` 仅供排查。AI Studio 定价页为 SPA，请用浏览器 / WebFetch（`?v=fresh1`）交叉核对。
- 抓取后必须运行 `scripts/gemini/verify_models.py`，把官方文本中的 `gemini-*` 模型 ID 与 `data/gemini.json` 做差集，缺失即 exit 1。
- 核对顺序：`fetch_docs.py models pricing` → `verify_models.py` → 发布博客 / AI Studio 定价页交叉确认 → 更新 data → `make_gemini_en.py` → `render_guide.py`。

```bash
# 标准 Gemini 更新链路（项目根目录执行）
python .claude/skills/model-guide/scripts/gemini/fetch_docs.py models pricing -o _g_gemini/
python .claude/skills/model-guide/scripts/gemini/verify_models.py _g_gemini/models.txt _g_gemini/pricing.txt
python .claude/skills/model-guide/scripts/gemini/make_gemini_en.py
python .claude/skills/model-guide/scripts/render_guide.py .claude/skills/model-guide/data/gemini.json -o gemini-model-userguide.html
```

## 各页面内容与用途

| 页面 | 提供的关键字段 |
|---|---|
| models | 端点 ID、Stable/Preview 标记、Shut down 模型清单、命名规则（stable/preview/latest/experimental） |
| pricing | 输入/输出价（$ / 1M tokens）、促销价截止日期（如 2026 促销价至 2026-12-31）、缓存价、Batch/Flex/Priority 倍率、Grounding 免费额度与费率 |
| deprecations | 弃用公告日、关停日、替代模型、灰色已关停标注 |
| AI Studio pricing / Gemini 发布博客 | 新模型发布与定价交叉核对（如 Gemini 4 Carbon / Hydrogen / Neon），models 页滞后时以此补录 |

## 价格口径与档位映射

价格为 **USD / 1M tokens**（Paid Tier，Standard 档，促销价），映射到页面 6 档阶梯条：

| 档位 | 格数 | 输入价区间 | 示例 |
|---|---|---|---|
| 天价 | 6 | $100+ | （无） |
| 昂贵 | 5 | $10-100 | （无） |
| 较贵 | 4 | $2-10 | gemini-3.1-pro-preview $2、gemini-3.5-transcribe $2、robotics-er-2 $2 |
| 适中 | 3 | $0.5-2 | gemini-3.7/3.6-flash $0.75、gemini-2.5-pro $1.25、tts $0.5-1、omni $1.5 |
| 实惠 | 2 | $0.1-0.5 | gemini-2.5-flash $0.3、3.1-flash-lite $0.25、embedding-2 $0.2 |
| 白菜价 | 1 | <$0.1 | （2.5-flash-lite $0.1 边界） |

- 定档按 Paid Tier Standard 输入促销价；促销截止日期写入章节 desc
- 视频（Veo）按秒、音乐（Lyria）按首、图像按张计费——用"计费"列写原文，不套档位
- Live/Translate/TTS 音频类按 token 计费且音频价高于文本，直接以输入价定档即可（不像 Qwen 音频按市场失真）

## 数据注意点

- **推理档位**：Gemini 3.x/2.5 全系输出价含思考 token（均可思考）——pro=5 最强、flash=4 深度（3.7）/3 标准（3.5）、lite=2 基础、非思考（TTS/Transcribe 等）=1 快速（编辑性映射，官方无格数）
- **速度档位**：lite=5、flash/live=4-5、pro=3、视频生成=1（编辑性估计）
- **弃用表收录规则**：只收录主表已存在模型（同 OpenAI/Qwen）；已关停的 gemini-2.0-flash、imagen-4.0-generate-001、veo-3.0-generate-001 以「弃用」徽章保留在主表中并同步进弃用表
- **关停日期语义**：官方注明"关停日期为最早可能日期"，以提前通知为准——deprecated 表的日期列照录原文
- **命名特例**：`gemini-embedding-2-preview` 端点仍在用，但 deprecations 中"embedding-2-preview → gemini-embedding-2"指预览期结束转正式，不要误列为关停
- **Gemma**：开源免费，不在 Gemini API 价格体系内（pricing 页 Gemma 章节全部 Not available），价格单元格用 `{"raw": 开源免费}` 而非档位
- **快照/日期后缀**：`-MM-YYYY` 预览快照（如 native-audio-preview-12-2025）保留原样列示；`-latest` 别名不单列
- **PDF 模态**：Google 官方将 PDF 列为独立输入模态（text、image、video、audio、pdf）。Gemini 3 全系、Gemini 2.5 主力模型、Gemini 2.0 及 `gemini-embedding-2-preview` 均支持 PDF 输入；图像生成、`computer-use`、音频专用、机器人、Gemma 等模型不单独标注 PDF
