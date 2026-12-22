# -*- coding: utf-8 -*-
"""data/kimi.json → data/kimi-en.json（英文版）。

翻译策略：语言中立字段（模型 ID、价格数值、档位 key、模态 key、ctx 数值、URL、
HTML 标签、lifecycle key）原样保留；编辑字段按 TRANSLATE 精确匹配翻译；
漏翻的中文会告警（exit 1）。生成 data/kimi-en.json，不改动中文数据源。
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))  # .claude/skills/model-guide
SRC = os.path.join(SKILL_DIR, 'data', 'kimi.json')
DST = os.path.join(SKILL_DIR, 'data', 'kimi-en.json')

CJK = re.compile(r'[\u4e00-\u9fff]')

# ===== 翻译表（完整枚举 kimi.json 中的可译编辑字段）=====
TRANSLATE = {
    # ---- meta ----
    'Moonshot Kimi 模型选择指南 2026': 'Moonshot Kimi Model Selection Guide 2026',
    'Moonshot Kimi 模型选择指南': 'Moonshot Kimi Model Selection Guide',
    'Kimi K3.1 Pro / K3 全系解析 · 1M 上下文 · 原生视觉理解 · 思考常开 + reasoning_effort · K2 系列退役迁移 — 数据来源：<a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">官方模型清单</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">推理价格</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">参数对照</a>（2026-12-07 同步）· 推理 / 速度档位为编辑性估计（官方无分级格数）':
        'Full Kimi K3.1 Pro / K3 lineup · 1M context · native visual understanding · always-on thinking with reasoning_effort · K2 retirement & migration — Sources: <a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">official model list</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">inference pricing</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">parameter reference</a> (synced 2026-12-07) · Reasoning / speed tiers are editorial estimates (no official grids)',
    '收录模型': 'Models',
    '模型系列': 'Model families',
    '最大上下文': 'Max context',
    'kimi-k3.1-pro = 当前最强旗舰 · -highspeed = 同智能 2-3× 速度 · kimi-k3 = 上一代开源旗舰 · K3 全系 1M 上下文 + 思考常开（reasoning_effort 调深度）· K2 系列 2026 年 12 月底退役 · 价格为 USD / 1M tokens':
        'kimi-k3.1-pro = most capable flagship · -highspeed = same intelligence at 2-3× speed · kimi-k3 = previous open-source flagship · all K3 models: 1M context + always-on thinking (depth via reasoning_effort) · K2 series retires end of Dec 2026 · prices in USD / 1M tokens',
    '数据来源：<a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">Kimi 官方模型清单</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">推理价格</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">模型参数对照</a> · <a href="https://platform.kimi.ai/docs/pricing/batch" target="_blank" rel="noopener noreferrer">Batch 价格</a>（2026-12-07 同步）':
        'Sources: <a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">Kimi official model list</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">inference pricing</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">model parameter reference</a> · <a href="https://platform.kimi.ai/docs/pricing/batch" target="_blank" rel="noopener noreferrer">Batch pricing</a> (synced 2026-12-07)',

    # ---- 通用 section 字段 ----
    '快速选型': 'Quick Picks',
    '按任务类型直达推荐模型（价格均为 USD / 1M tokens，输入/输出）':
        'Direct recommendation by task type (prices in USD / 1M tokens, input/output)',
    '命名规律速查': 'Naming Conventions',
    '命名规律': 'Naming',
    '掌握这些规律，看到任何 Kimi 模型名都能秒懂其定位':
        'Understand these patterns and instantly grasp any Kimi model name',
    'K3 系列现役模型': 'K3 Series (current)',
    'K3 系列': 'K3 Series',
    'K2 系列（过渡期，2026 年 12 月底退役）': 'K2 Series (transition, retiring end of Dec 2026)',
    'K2 过渡期': 'K2 transition',
    '已弃用模型': 'Deprecated Models',
    '已弃用': 'Deprecated',
    '场景能力矩阵': 'Capability Matrix',
    '能力矩阵': 'Capability Matrix',
    '按典型场景快速找到首选与备选模型':
        'Find the primary and fallback model by typical scenario',

    # ---- 通用列头 ----
    '模型 ID': 'Model ID', '定位': 'Tier', '价格': 'Price', '模态': 'Modality',
    '推理': 'Reasoning', '速度': 'Speed', '上下文': 'Context', '输入': 'Input',
    '输出': 'Output', '说明': 'Notes',
    '命名元素': 'Element', '含义': 'Meaning', '示例': 'Example',
    '生命周期': 'Lifecycle', '替代方案': 'Replacement',
    '场景': 'Scenario', '推荐模型': 'Recommended', '备选模型': 'Alternatives',
    '关键能力': 'Key capability',

    # ---- quick 卡片任务 ----
    '日常对话 / 写作': 'Chat / Writing',
    '最难推理 / 长程 Agent': 'Hardest reasoning / long-horizon Agent',
    '专业编程 / 软件工程': 'Coding / software engineering',
    '图像 / 视频理解': 'Image / video understanding',
    '超长文档处理': 'Long-document processing',
    '低延迟实时交互': 'Low-latency realtime interaction',
    '批量离线任务': 'Batch offline jobs',
    '成本敏感（存量用户）': 'Cost-sensitive (existing users)',

    # ---- 命名规律表 ----
    'K3.1 系列首款模型，当前最强旗舰（3T 级开放权重）':
        'First model of the K3.1 series and the most capable flagship to date (3T-class open-weight)',
    '同智能水平的高速版，官方称 2-3× 速度':
        'High-speed variant with the same intelligence; officially 2-3× faster',
    '上一代旗舰，2.8T 参数、全球首个 3T 级开源模型':
        'Previous-generation flagship; 2.8T parameters, the world\'s first open-source 3T-class model',
    'K2 代编程模型，thinking 与 Preserved Thinking 常开':
        'K2-generation coding model; thinking and Preserved Thinking are always on',
    'K2 代通用模型，thinking 默认开、可关闭':
        'K2-generation general model; thinking on by default and can be disabled',
    '初代 Moonshot 系列，按上下文长度分档（已弃用）':
        'First-generation Moonshot series, tiered by context length (deprecated)',
    '初代视觉理解预览版（已弃用）': 'First-generation vision preview (deprecated)',
    'K2 代思考版 / 加速版（已弃用）': 'K2-generation thinking / turbo variants (deprecated)',
    '预览快照 / 旧版浮动别名（已弃用）': 'Preview snapshots / legacy floating alias (deprecated)',

    # ---- K3 系列 desc / mdesc ----
    '当前 API 在售的 K3 系列：全系 1,048,576 tokens 上下文、原生视觉理解（文本 / 图像 / 视频输入）、思考常开不可关，推理深度由 reasoning_effort（low / high / max，默认 max）调节；上下文缓存自动开启（默认 TTL 5m），命中按缓存输入价计费、写入按 5m / 1h 分档；kimi-k3.1-pro 与 kimi-k3 支持 Batch（标准价 60%）':
        'Currently sold K3 series: 1,048,576-token context across the board, native visual understanding (text / image / video input), always-on thinking that cannot be disabled — depth is tuned via reasoning_effort (low / high / max, default max); context caching is enabled automatically (default TTL 5m), hits billed at the cached-input price and writes billed by 5m / 1h TTL tier; kimi-k3.1-pro and kimi-k3 support Batch at 60% of the standard price',
    'K3.1 系列首款、当前最强旗舰（3T 级开放权重，K3 后训练版）：输入 $2.00 / 输出 $10.00，缓存输入 $0.20，缓存写入 5m $2.00 / 1h $4.00；思考常开不可关，<span class="mono-dim">reasoning_effort</span> 支持 low / high / max（默认 max）；<span class="mono-dim">max_completion_tokens</span> 默认 128K、最高 1M；支持 Batch（标准价 60%）；旗舰需最低 $1 充值解锁':
        'First K3.1 model and the most capable flagship to date (3T-class open-weight, post-trained from K3): input $2.00 / output $10.00, cached input $0.20, cache writes 5m $2.00 / 1h $4.00; thinking is always on, <span class="mono-dim">reasoning_effort</span> accepts low / high / max (default max); <span class="mono-dim">max_completion_tokens</span> defaults to 128K and can be raised to 1M; Batch supported at 60% of the standard price; unlocked after a minimum $1 top-up',
    'K3.1 Pro 高速版：同智能水平，官方称 2-3× 速度；输入 $4.00 / 输出 $20.00，缓存输入 $0.20，缓存写入 5m $4.00 / 1h $8.00；思考常开 + <span class="mono-dim">reasoning_effort</span>；适合低延迟交互与实时 Agent':
        'High-speed K3.1 Pro: same intelligence, officially 2-3× the speed; input $4.00 / output $20.00, cached input $0.20, cache writes 5m $4.00 / 1h $8.00; always-on thinking + <span class="mono-dim">reasoning_effort</span>; suited to low-latency interaction and realtime agents',
    '上一代旗舰，2.8T 参数、全球首个 3T 级开源模型（Kimi Delta Attention 混合线性注意力 + Attention Residuals）：输入 $3.00 / 输出 $15.00，缓存输入 $0.30，缓存写入 5m $3.00 / 1h $6.00；思考常开 + <span class="mono-dim">reasoning_effort</span>；支持 Batch（标准价 60%）':
        'Previous-generation flagship; 2.8T parameters and the world\'s first open-source 3T-class model (Kimi Delta Attention hybrid linear attention + Attention Residuals): input $3.00 / output $15.00, cached input $0.30, cache writes 5m $3.00 / 1h $6.00; always-on thinking + <span class="mono-dim">reasoning_effort</span>; Batch supported at 60% of the standard price',

    # ---- K2 系列 desc / mdesc ----
    'K2 系列仍出现在官方价格页（存量用户可继续调用），但自 2026-10-31 起对新注册用户不可用，官方计划 2026 年 12 月底全部退役；全系 262,144 tokens 上下文、纯文本输入，迁移目标 kimi-k3.1-pro；官方 Batch 价格表另收录 kimi-k2.7-code 与 kimi-k2.6（标准价 60%，无缓存写入分档），kimi-k2.7-code-highspeed 未列入（pricing/chat 正文仍只写 K3 两款支持 Batch）':
        'The K2 series is still listed on the official pricing page (existing users can keep calling it), but it has been closed to newly registered users since 2026-10-31 and is planned to retire entirely by the end of December 2026; 262,144-token context and text-only input across the series; migrate to kimi-k3.1-pro; the official Batch pricing table also lists kimi-k2.7-code and kimi-k2.6 (60% of the standard price, no cache-write tiers), while kimi-k2.7-code-highspeed is not listed (the pricing/chat prose still mentions only the two K3 models)',
    'K2 代编程模型，thinking 与 Preserved Thinking 常开；输入 $0.95 / 输出 $4.00，缓存输入 $0.19；Batch 价 $0.57 / $2.40、缓存输入 $0.114（标准价 60%）；<span class="mono-dim">tool_choice="required"</span> 会报错；2026-10-31 起新用户不可用，预计 2026 年 12 月底退役':
        'K2-generation coding model with thinking and Preserved Thinking always on; input $0.95 / output $4.00, cached input $0.19; Batch price $0.57 / $2.40 with cached input $0.114 (60% of the standard price); <span class="mono-dim">tool_choice="required"</span> returns an error; closed to new users since 2026-10-31, retirement expected in late December 2026',
    'kimi-k2.7-code 高速版，参数约束与标准版一致；输入 $1.90 / 输出 $8.00，缓存输入 $0.38；官方 Batch 价格表未收录；2026-10-31 起新用户不可用，预计 2026 年 12 月底退役':
        'High-speed kimi-k2.7-code with the same parameter constraints as the standard version; input $1.90 / output $8.00, cached input $0.38; not listed in the official Batch pricing table; closed to new users since 2026-10-31, retirement expected in late December 2026',
    'K2 代通用模型，thinking 默认开启、可通过 <span class="mono-dim">thinking.type="disabled"</span> 关闭；输入 $0.95 / 输出 $4.00，缓存输入 $0.16；Batch 价 $0.57 / $2.40、缓存输入 $0.10（标准价 60%）；2026-10-31 起新用户不可用，预计 2026 年 12 月底退役':
        'K2-generation general model; thinking is on by default and can be turned off with <span class="mono-dim">thinking.type="disabled"</span>; input $0.95 / output $4.00, cached input $0.16; Batch price $0.57 / $2.40 with cached input $0.10 (60% of the standard price); closed to new users since 2026-10-31, retirement expected in late December 2026',

    # ---- 已弃用区 ----
    '官方模型清单「Deprecated Models」区已标 Deprecated 的模型；官方未公布具体退役日期与一对一替代方案，替代列统一指向当前旗舰':
        'Models marked Deprecated in the "Deprecated Models" section of the official model list; no retirement dates or one-to-one replacements are published, so the replacement column points to the current flagship',
    '官方仅标 Deprecated，未公布退役日期与一对一替代方案':
        'Officially marked Deprecated only; no retirement date or one-to-one replacement published',
    '初代 Moonshot 8K 上下文版本；官方仅标 Deprecated':
        'First-generation Moonshot 8K-context version; officially marked Deprecated only',
    '初代 Moonshot 32K 上下文版本；官方仅标 Deprecated':
        'First-generation Moonshot 32K-context version; officially marked Deprecated only',
    '初代 Moonshot 128K 上下文版本；官方仅标 Deprecated':
        'First-generation Moonshot 128K-context version; officially marked Deprecated only',
    '初代 Moonshot 自动上下文版本；官方仅标 Deprecated':
        'First-generation Moonshot auto-context version; officially marked Deprecated only',
    '初代视觉理解预览版（8K）；官方仅标 Deprecated':
        'First-generation vision preview (8K); officially marked Deprecated only',
    '初代视觉理解预览版（32K）；官方仅标 Deprecated':
        'First-generation vision preview (32K); officially marked Deprecated only',
    '初代视觉理解预览版（128K）；官方仅标 Deprecated':
        'First-generation vision preview (128K); officially marked Deprecated only',
    'K2 日期快照预览版；官方仅标 Deprecated':
        'K2 date-snapshot preview; officially marked Deprecated only',
    'K2 加速预览版；官方仅标 Deprecated':
        'K2 turbo preview; officially marked Deprecated only',
    'K2 思考版；官方仅标 Deprecated':
        'K2 thinking variant; officially marked Deprecated only',
    'K2 思考加速版；官方仅标 Deprecated':
        'K2 thinking-turbo variant; officially marked Deprecated only',
    '旧版浮动别名；官方仅标 Deprecated':
        'Legacy floating alias; officially marked Deprecated only',
    '早期思考预览版；官方仅标 Deprecated':
        'Early thinking preview; officially marked Deprecated only',

    # ---- 能力矩阵 ----
    '最难推理 / 长程 Agent': 'Hardest reasoning / long-horizon Agent',
    '专业编程 / 软件工程': 'Coding / software engineering',
    '超长文档处理': 'Long-document processing',
    '~100万 token': '~1M tokens',
    '图像 / 视频理解': 'Image / video understanding',
    '低延迟实时交互': 'Low-latency realtime interaction',
    '批量离线任务': 'Batch offline jobs',
    '成本敏感（存量用户）': 'Cost-sensitive (existing users)',
    '<span class="tag t-teal">思考常开</span> <span class="tag t-green">reasoning_effort</span> <span class="mono-dim">默认 max</span>':
        '<span class="tag t-teal">Always-on thinking</span> <span class="tag t-green">reasoning_effort</span> <span class="mono-dim">default max</span>',
    '<span class="tag t-teal">长程编码</span> <span class="tag t-green">1M 上下文</span> <span class="mono-dim">Terminal-Bench 4.0 65.7%</span>':
        '<span class="tag t-teal">Long-horizon coding</span> <span class="tag t-green">1M context</span> <span class="mono-dim">Terminal-Bench 4.0 65.7%</span>',
    '<span class="tag t-green">1M 上下文</span> <span class="tag t-teal">自动缓存</span> <span class="mono-dim">缓存输入 $0.20</span>':
        '<span class="tag t-green">1M context</span> <span class="tag t-teal">Auto caching</span> <span class="mono-dim">cached input $0.20</span>',
    '<span class="tag t-teal">原生视觉</span> <span class="tag t-green">图片 + 视频</span> <span class="mono-dim">base64 / ms://</span>':
        '<span class="tag t-teal">Native vision</span> <span class="tag t-green">Image + video</span> <span class="mono-dim">base64 / ms://</span>',
    '<span class="tag t-green">2-3× 速度</span> <span class="mono-dim">同智能水平</span>':
        '<span class="tag t-green">2-3× speed</span> <span class="mono-dim">same intelligence</span>',
    '<span class="tag t-teal">Batch 60%</span> <span class="mono-dim">异步并发</span>':
        '<span class="tag t-teal">Batch 60%</span> <span class="mono-dim">async concurrency</span>',
    '<span class="tag t-amber">2026-12 退役</span> <span class="mono-dim">$0.95 / $4.00</span>':
        '<span class="tag t-amber">Retires 2026-12</span> <span class="mono-dim">$0.95 / $4.00</span>',

    # ---- 徽章 ----
    '推荐': 'Rec', '弃用': 'Deprecated', '预览': 'Preview', '开源': 'OSS',
    'GA': 'GA', '正式版': 'GA',
}

TRANSLATE.update({
    'Kimi K3.2 Flash / K3.1 Pro / K3 全系解析 · 1M 上下文 · 原生视觉理解 · 思考常开 + reasoning_effort · K2 系列退役迁移 — 数据来源：<a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">官方模型清单</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">推理价格</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">参数对照</a>（2026-12-22 同步）· 推理 / 速度档位为编辑性估计（官方无分级格数）':
        'Full Kimi K3.2 Flash / K3.1 Pro / K3 lineup · 1M context · native visual understanding · always-on thinking with reasoning_effort · K2 retirement & migration — Sources: <a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">official model list</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">inference pricing</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">parameter reference</a> (synced 2026-12-22) · Reasoning / speed tiers are editorial estimates (no official grids)',
    '数据来源：<a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">Kimi 官方模型清单</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">推理价格</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">模型参数对照</a> · <a href="https://platform.kimi.ai/docs/pricing/batch" target="_blank" rel="noopener noreferrer">Batch 价格</a>（2026-12-22 同步）':
        'Sources: <a href="https://platform.kimi.ai/docs/models" target="_blank" rel="noopener noreferrer">Kimi official model list</a> · <a href="https://platform.kimi.ai/docs/pricing/chat" target="_blank" rel="noopener noreferrer">inference pricing</a> · <a href="https://platform.kimi.ai/docs/api/models-overview" target="_blank" rel="noopener noreferrer">model parameter reference</a> · <a href="https://platform.kimi.ai/docs/pricing/batch" target="_blank" rel="noopener noreferrer">Batch pricing</a> (synced 2026-12-22)',
    'kimi-k3.1-pro = 当前最强旗舰 · kimi-k3.2-flash = 首款 Flash 高吞吐低成本模型 · -highspeed = 同智能 2-3× 速度 · kimi-k3 = 上一代开源旗舰 · K3 全系 1M 上下文 + 思考常开（reasoning_effort 调深度）· K2 系列 2026 年 12 月底退役 · 价格为 USD / 1M tokens':
        'kimi-k3.1-pro = most capable flagship · kimi-k3.2-flash = first Flash model for high-throughput, low-cost workloads · -highspeed = same intelligence at 2-3× speed · kimi-k3 = previous open-source flagship · all K3 models: 1M context + always-on thinking (depth via reasoning_effort) · K2 series retires end of Dec 2026 · prices in USD / 1M tokens',
    '高频低成本 / 高吞吐': 'High-frequency, low-cost / high throughput',
    '高吞吐 / 低成本': 'High throughput / low cost',
    '首款 Flash': 'First Flash model',
    'K3.2 系列首款 Flash 模型，主打速度与成本效率（1M 上下文）':
        'First Flash model of the K3.2 line, focused on speed and cost efficiency (1M context)',
    '当前在售的 K3 系列（kimi-k3.2-flash / k3.1-pro / k3）：全系 1,048,576 tokens 上下文、原生视觉理解（文本 / 图像 / 视频输入）、思考常开不可关，推理深度由 reasoning_effort 调节（kimi-k3.2-flash 支持 low / medium / high / xhigh / max，其余为 low / high / max，默认均为 max）；上下文缓存自动开启（默认 TTL 5m），命中按缓存输入价计费、写入按 5m / 1h 分档；kimi-k3.1-pro 与 kimi-k3 支持 Batch（标准价 60%），kimi-k3.2-flash 暂未列入 Batch 与公开 API，需联系销售开通':
        'Current K3 series sold on the API (kimi-k3.2-flash / k3.1-pro / k3): 1,048,576-token context across the board, native visual understanding (text / image / video input), always-on thinking that cannot be disabled, depth tuned via reasoning_effort (kimi-k3.2-flash supports low / medium / high / xhigh / max; the others low / high / max; default max); context caching is enabled automatically (default TTL 5m), hits billed at the cached-input price and writes billed by 5m / 1h TTL tier; kimi-k3.1-pro and kimi-k3 support Batch at 60% of the standard price, while kimi-k3.2-flash is not yet listed for Batch or the public API and requires contacting sales for access',
    'Kimi 首款 Flash 模型（2026-12-22 发布）：面向日常高频、低延迟与高吞吐场景；输入 $0.30 / 输出 $1.20，缓存输入 $0.006（较普通输入便宜 98%），缓存写入 5m $0.30 / 1h $0.60，全 1M 上下文统一计价；思考常开不可关，<span class="mono-dim">reasoning_effort</span> 支持 low / medium / high / xhigh / max（默认 max）；<span class="mono-dim">max_completion_tokens</span> 默认 128K、最高 1M；目前需联系销售开通，暂未全面上线 API；推理 / 速度档位为编辑性估计':
        'Kimi\'s first Flash model (released 2026-12-22) for high-frequency, latency-sensitive and high-throughput everyday workloads; input $0.30 / output $1.20, cached input $0.006 (98% less than uncached input), cache writes 5m $0.30 / 1h $0.60, flat pricing across the full 1M context; thinking is always on and cannot be disabled, <span class="mono-dim">reasoning_effort</span> supports low / medium / high / xhigh / max (default max); <span class="mono-dim">max_completion_tokens</span> defaults to 128K and can be raised to 1M; currently requires contacting sales and is not yet generally available on the API; reasoning / speed tiers are editorial estimates',
    '<span class="tag t-teal">1M 上下文</span> <span class="mono-dim">$0.30 / $1.20</span>':
        '<span class="tag t-teal">1M context</span> <span class="mono-dim">$0.30 / $1.20</span>',
})

MISSING = []


def tr(s):
    """递归翻译 str；dict/list 深入内部（覆盖 price 的 {"raw": html}、
    ctx 高亮 {"v": "…", "hi": true}、badges 数组等嵌套结构），避免漏翻。"""
    if isinstance(s, str):
        if s in TRANSLATE:
            return TRANSLATE[s]
        if CJK.search(s):
            MISSING.append(s)
        return s
    if isinstance(s, dict):
        return {k: tr(v) for k, v in s.items()}
    if isinstance(s, list):
        return [tr(x) for x in s]
    return s


def tr_cell(t, v):
    """按单元格类型翻译；dict 覆盖格取其 'v' 字段"""
    if isinstance(v, dict) and 't' in v:
        v = dict(v)
        v['v'] = tr(v['v'])
        return v
    if t == 'model_id':
        if isinstance(v, dict):
            v = dict(v)
            v['badges'] = [tr(b) for b in v.get('badges', [])]
        return v
    if t == 'flow':
        v = dict(v)
        v['label'] = tr(v['label'])
        return v
    if t == 'scene':
        v = dict(v)
        v['text'] = tr(v['text'])
        if 'note' in v:
            v['note'] = tr(v['note'])
        return v
    return tr(v)


def main():
    data = json.load(open(SRC, encoding='utf-8'))
    meta = data['meta']
    meta['lang'] = 'en'
    meta['lang_switch'] = {
        'zh': {'href': 'kimi-model-userguide.html', 'label': '中'},
        'en': {'href': 'kimi-model-userguide-en.html', 'label': 'EN'},
    }
    for k in ('title', 'eyebrow', 'h1', 'hero_desc', 'footer_title', 'footer_rules',
              'footer_sources'):
        meta[k] = tr(meta[k])
    for s in meta['stats']:
        s['label'] = tr(s['label'])

    # legend_overrides：ranges 为语言中立数值（不译），note 为可译单位说明
    if 'legend_overrides' in data:
        ov = data['legend_overrides']
        if 'note' in ov:
            ov['note'] = tr(ov['note'])

    for sec in data['sections']:
        for k in ('title', 'desc', 'nav'):
            if k in sec:
                sec[k] = tr(sec[k])
        if sec.get('kind') == 'quick':
            for c in sec['cards']:
                c['task'] = tr(c['task'])
        elif sec.get('kind') == 'table':
            sec['columns'] = [tr(c) for c in sec['columns']]
            rts = sec['row_types']
            for row in sec['rows']:
                for i, (t, v) in enumerate(zip(rts, row)):
                    row[i] = tr_cell(t, v)

    json.dump(data, open(DST, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'wrote {DST}')
    if MISSING:
        print(f'!! 以下 {len(MISSING)} 条中文未翻译（请补充 TRANSLATE）:')
        for m in sorted(set(MISSING)):
            print('  -', m)
        sys.exit(1)
    print('全部中文已翻译')


if __name__ == '__main__':
    main()
