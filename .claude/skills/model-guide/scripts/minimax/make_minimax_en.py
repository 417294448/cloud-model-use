# -*- coding: utf-8 -*-
"""data/minimax.json → data/minimax-en.json（英文版）。

翻译策略：语言中立字段（模型 ID、人民币单价、模态 key、ctx 数值、URL、HTML 标签、
lifecycle key）原样保留；编辑字段按 TRANSLATE 精确匹配翻译；漏翻的中文会告警（exit 1）。
生成 data/minimax-en.json，不改动中文数据源。
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))  # .claude/skills/model-guide
SRC = os.path.join(SKILL_DIR, 'data', 'minimax.json')
DST = os.path.join(SKILL_DIR, 'data', 'minimax-en.json')

CJK = re.compile(r'[\u4e00-\u9fff]')

TRANSLATE = {
    # ---- meta ----
    'MiniMax 模型选择指南 2026': 'MiniMax Model Selection Guide 2026',
    'MiniMax 模型选择指南': 'MiniMax Model Selection Guide',
    '语言 / 视频 / 图片 / 语音全模态 · M4 旗舰 1M 上下文 · H3 视频最高 2K · Speech-2.8 语音 — 数据来源：<a href="https://platform.minimax.cn/docs/pricing/overview" target="_blank" rel="noopener noreferrer">定价概览</a> · <a href="https://platform.minimax.cn/docs/faq/models" target="_blank" rel="noopener noreferrer">模型列表</a> · <a href="https://platform.minimax.cn/docs/guides/models-intro" target="_blank" rel="noopener noreferrer">模型概览</a> · <a href="https://platform.minimax.cn/docs/guides/text-generation" target="_blank" rel="noopener noreferrer">文本生成指南</a>（2026-12-07 同步）· 价格列直显官方人民币单价（不套 USD 阶梯档），推理 / 速度档位为编辑性估计（官方无分级格数）':
        'Language / video / image / speech — full multimodal lineup · M4 flagship with 1M context · H3 video up to 2K · Speech-2.8 voice — Sources: <a href="https://platform.minimax.cn/docs/pricing/overview" target="_blank" rel="noopener noreferrer">pricing overview</a> · <a href="https://platform.minimax.cn/docs/faq/models" target="_blank" rel="noopener noreferrer">model list</a> · <a href="https://platform.minimax.cn/docs/guides/models-intro" target="_blank" rel="noopener noreferrer">models intro</a> · <a href="https://platform.minimax.cn/docs/guides/text-generation" target="_blank" rel="noopener noreferrer">text generation guide</a> (synced 2026-12-07) · The price column shows official CNY prices verbatim (no USD tier ladder); reasoning / speed tiers are editorial estimates (no official grids)',
    '收录模型': 'Models',
    '模型系列': 'Model families',
    '最大上下文': 'Max context',
    'MiniMax-M4 = 2.74T 原生多模态开源旗舰（1M 上下文）· -M3.1-Flash = 上一代 Frontier Coding（思考深度可调）· MiniMax-H3 = 2K 视频旗舰 · -Lite = 低成本批量 · speech-2.8-hd / -turbo = 语音合成 · 价格为人民币（元）官方单价 · M2.5 / M2.7 系列 2026-11-18 下线、音乐模型 2026-08-20 下线':
        'MiniMax-M4 = 2.74T native-multimodal open-source flagship (1M context) · -M3.1-Flash = previous-gen Frontier Coding with adjustable thinking depth · MiniMax-H3 = 2K video flagship · -Lite = low-cost batch · speech-2.8-hd / -turbo = speech synthesis · prices are official CNY prices · M2.5 / M2.7 series retired 2026-11-18, music models retired 2026-08-20',
    '数据来源：<a href="https://platform.minimax.cn/docs/pricing/overview" target="_blank" rel="noopener noreferrer">MiniMax 定价概览</a> · <a href="https://platform.minimax.cn/docs/faq/models" target="_blank" rel="noopener noreferrer">模型列表</a> · <a href="https://platform.minimax.cn/docs/guides/models-intro" target="_blank" rel="noopener noreferrer">模型概览</a> · <a href="https://platform.minimax.cn/docs/guides/text-generation" target="_blank" rel="noopener noreferrer">文本生成指南</a>（2026-12-07 同步）':
        'Sources: <a href="https://platform.minimax.cn/docs/pricing/overview" target="_blank" rel="noopener noreferrer">MiniMax pricing overview</a> · <a href="https://platform.minimax.cn/docs/faq/models" target="_blank" rel="noopener noreferrer">model list</a> · <a href="https://platform.minimax.cn/docs/guides/models-intro" target="_blank" rel="noopener noreferrer">models intro</a> · <a href="https://platform.minimax.cn/docs/guides/text-generation" target="_blank" rel="noopener noreferrer">text generation guide</a> (synced 2026-12-07)',

    # ---- section 标题 / nav / desc ----
    '快速选型': 'Quick Picks',
    '按任务类型直达推荐模型（价格均为人民币官方单价，单位见各表说明）':
        'Direct recommendation by task type (prices are official CNY prices; units are noted in each table)',
    '命名规律速查': 'Naming Conventions',
    '命名规律': 'Naming',
    'MiniMax 模型 ID 混用大小写（MiniMax-M4 / speech-2.8-hd），后缀决定定位':
        'MiniMax model IDs mix letter cases (MiniMax-M4 / speech-2.8-hd); the suffix decides the positioning',
    '语言模型': 'Language Models',
    '三款均为原生多模态、1,000,000 tokens 上下文；深度思考默认开启且不可关闭（传 thinking.type=disabled 或 effort=none 返回 400），只能通过 effort 档位调节深度；价格单位为元 / 百万 tokens（依次为输入 / 输出 / 缓存读取）':
        'All three are native multimodal models with a 1,000,000-token context; deep thinking is on by default and cannot be disabled (thinking.type=disabled or effort=none returns 400), so depth is tuned only via the effort tiers; prices are in CNY per million tokens (input / output / cache read, in that order)',
    '视频模型': 'Video Models',
    'H3 系列按秒计费：输出视频与输入视频分别计价（同一模型同分辨率下各任务类型同价），输入图片超出免费额度后按张计费，音频输入免费；四款生成模型均支持文生 t2v / 图生 i2v / 首尾帧 fl2v / 多模态参考 ref（参考生支持图片、视频、音频）':
        'The H3 series is billed per second: output video and input video are charged separately (all task types share the same unit price for a given model and resolution), input images are charged per image beyond the free allowance, and audio input is free; all four generation models support text-to-video (t2v), image-to-video (i2v), first-last-frame (fl2v) and multimodal reference (ref: image, video and audio)',
    '图片模型': 'Image Models',
    'H3-Image 系列按 token 计费（文本输入 / 图片输入 / 图片输出三项单价不同），支持文生图与图片编辑（1–16 张参考图）、流式输出；最终交付图片宽 × 高 ≥ 1660 万像素（4K）时整次请求限时 5 折':
        'The H3-Image series is billed per token (text input / image input / image output have different unit prices) and supports text-to-image plus image editing (1-16 reference images) with streaming output; when the delivered image is at least 16.6 megapixels (4K), the whole request is 50% off for a limited time',
    '语音模型': 'Speech Models',
    '语音合成按字符计费（1 汉字 = 2 字符，英文字母 / 标点 / 空格各算 1 字符），同步 T2A 与异步长文本 T2A Async 同价，异步单次最大支持 100 万字符；语音识别按小时计费':
        'Speech synthesis is billed per character (1 Chinese character = 2 characters; letters, punctuation and spaces count as 1 each); synchronous T2A and asynchronous long-text T2A Async share the same price, with up to 1,000,000 characters per async request; speech recognition is billed per hour',
    '工具与资源包': 'Tools & Resource Packs',
    '服务端工具按次计费；音色管理按音色计费（生成 / 复刻时不收费，首次用于合成时计入）；语音资源包为预付额度，HD 与 Turbo 系列分别适用对应资源包，余量到期清零':
        'Server-side tools are billed per call; voice management is billed per voice (not charged at design / cloning time, only when the voice is first used for synthesis); speech resource packs are prepaid allowances — HD and Turbo series each use their own packs, and unused balance expires',
    '存量与已下线模型': 'Legacy & Retired Models',
    '存量 / 已下线': 'Legacy / Retired',
    '「存量」为上一代但仍在售的模型（faq/models 列为可用、定价页给出在售价，models-intro 归入历史模型折叠区）；「已下线」为官方模型列表标注已下线的模型':
        '"Legacy" means previous-generation models that are still on sale (listed as available in faq/models and priced on the pricing page, while models-intro files them under the historical-models accordion); "Retired" means models the official model list marks as offline',
    '场景能力矩阵': 'Capability Matrix',
    '能力矩阵': 'Capability Matrix',
    '按典型场景快速找到首选与备选模型':
        'Find the primary and fallback model by typical scenario',

    # ---- 通用列头 ----
    '模型 ID': 'Model ID', '定位': 'Tier', '价格': 'Price', '模态': 'Modality',
    '推理': 'Reasoning', '速度': 'Speed', '上下文': 'Context', '输入': 'Input',
    '输出': 'Output', '说明': 'Notes', '规格': 'Spec', '项目': 'Item',
    '命名元素': 'Element', '含义': 'Meaning', '示例': 'Example',
    '生命周期': 'Lifecycle', '替代方案': 'Replacement',
    '场景': 'Scenario', '推荐模型': 'Recommended', '备选模型': 'Alternatives',
    '关键能力': 'Key capability',

    # ---- quick 卡片 ----
    '日常对话 / 写作': 'Chat / Writing',
    '最难推理 / 长程编码': 'Hardest reasoning / long-horizon coding',
    'Agent / 工具调用': 'Agent / tool calling',
    '高品质视频生成': 'High-quality video generation',
    '低成本批量视频': 'Low-cost batch video',
    '图片生成 / 编辑': 'Image generation / editing',
    '高音质语音合成': 'High-fidelity speech synthesis',
    '低成本快速语音': 'Low-cost fast speech',
    '语音识别 / 字幕': 'Speech recognition / subtitles',

    # ---- 命名规律表 ----
    '2.74T 总参数原生多模态开源旗舰，1M 上下文':
        '2.74T-parameter native-multimodal open-source flagship with 1M context',
    '上一代 Frontier Coding 模型，思考深度可调':
        'Previous-generation Frontier Coding model with adjustable thinking depth',
    '更早一代 Frontier Coding 模型，不支持调节思考深度':
        'Earlier Frontier Coding model; thinking depth cannot be adjusted',
    '新一代开放通用多模态视频模型（最高 2K）':
        'New-generation open general multimodal video model (up to 2K)',
    '视频模型的速度 / 成本 / 多素材参考变体':
        'Speed / cost / multi-asset-reference variants of the video model',
    '768P→2K 视频再生成 / 视频提示词增强':
        '768P-to-2K video regeneration / video prompt enhancement',
    '图片生成标准版 / 极速版': 'Standard / high-speed image generation',
    '语音合成 HD（音质优先）/ Turbo（速度与成本）':
        'Speech synthesis HD (quality first) / Turbo (speed and cost)',
    '上一代图片生成模型 / 画风增强版':
        'Previous-generation image model / style-enhanced variant',
    '上一代视频模型（海螺系列）': 'Previous-generation video models (Hailuo series)',
    '已下线的语言模型 / 已下线的音乐模型':
        'Retired language models / retired music models',

    # ---- 语言模型 mdesc ----
    '2.74T 总参数 / 单 Token 激活 66B 的原生多模态开源旗舰，官方称迄今最智能；<span class="mono-dim">effort</span> 可取 low / medium / high / xhigh / max（默认 max）；支持 thinking 块与 interleaved thinking，OpenAI 兼容协议下思考内容走 <span class="mono-dim">reasoning_content</span>；输出上限官方未公布（文档示例 max_tokens 4096）':
        'Native-multimodal open-source flagship with 2.74T total parameters and 66B activated per token; officially the most intelligent model to date; <span class="mono-dim">effort</span> accepts low / medium / high / xhigh / max (default max); supports thinking blocks and interleaved thinking, with thinking content returned via <span class="mono-dim">reasoning_content</span> under the OpenAI-compatible protocol; the output limit is not published (docs use max_tokens 4096 as an example)',
    '原生多模态、1M 上下文的 Frontier Coding 模型，思考深度可调（<span class="mono-dim">effort</span> 五档，默认 max）；M2.5 / M2.7 系列下线后，M Plan 与 Token Plan 请求自 2026-10-19 起统一路由至本模型（原模型名保留为兼容入口）；输出上限官方未公布':
        'Native-multimodal Frontier Coding model with 1M context and adjustable thinking depth (<span class="mono-dim">effort</span> has five tiers, default max); after the M2.5 / M2.7 series retired, M Plan and Token Plan requests have been routed to this model since 2026-10-19 (original model names are kept as compatibility entries); the output limit is not published',
    '上一代 Frontier Coding 模型，永久五折：≤512k 输入 2.10 / 8.40 / 0.42，>512k 输入 4.20 / 16.80 / 0.84；优先服务（<span class="mono-dim">service_tier=priority</span>）按标准价 1.5×（3.15 / 12.60 / 0.63 与 6.30 / 25.20 / 1.26）；不支持调节思考深度；官方 models-intro 归入历史模型折叠区，faq/models 仍列为可用':
        'Previous-generation Frontier Coding model, permanently 50% off: 2.10 / 8.40 / 0.42 for inputs up to 512k, 4.20 / 16.80 / 0.84 above 512k; priority service (<span class="mono-dim">service_tier=priority</span>) is billed at 1.5× the standard price (3.15 / 12.60 / 0.63 and 6.30 / 25.20 / 1.26); thinking depth cannot be adjusted; models-intro files it under historical models while faq/models still lists it as available',

    # ---- 视频模型 规格 / mdesc ----
    '2K / 768P · 4–15s': '2K / 768P · 4-15s',
    '768P / 480P': '768P / 480P',
    '768P / 480P · 多素材参考': '768P / 480P · multi-asset reference',
    '768P → 2K': '768P → 2K',
    '提示词增强 · 元/百万 tokens': 'Prompt enhancement · CNY / M tokens',
    '画质优先，适合高品质视频创作；价格依次为 2K / 768P 输出视频每秒（输入视频同价）；输入图片 ¥0.20/张，每次任务前 5 张免费':
        'Quality first, suited to high-quality video creation; prices are 2K / 768P output video per second (input video is priced the same); input images are ¥0.20 each, with the first 5 images per task free',
    '兼顾质量与速度，适合日常内容创作；价格依次为 768P / 480P 输出视频每秒（输入视频同价）；输入图片 ¥0.20/张（前 5 张免费）':
        'Balances quality and speed for everyday content creation; prices are 768P / 480P output video per second (input video is priced the same); input images are ¥0.20 each (first 5 free)',
    '更低的成本，适合创意尝试与批量生成；价格依次为 768P / 480P 输出视频每秒（输入视频同价）；输入图片 ¥0.13/张（前 5 张免费）':
        'Lower cost for creative experiments and batch generation; prices are 768P / 480P output video per second (input video is priced the same); input images are ¥0.13 each (first 5 free)',
    'H3 系列扩展模型，支持图片、视频和音频参考；价格依次为 768P / 480P 输出视频每秒；输入视频 ¥0.97 / ¥0.37 每秒；输入图片 ¥0.50/张，每次任务前 2 张免费':
        'Extended H3-series model supporting image, video and audio references; prices are 768P / 480P output video per second; input video is ¥0.97 / ¥0.37 per second; input images are ¥0.50 each, with the first 2 images per task free',
    '把 MiniMax-H3 生成的 768P 视频再生成为 2K；价格依次为输出视频每秒 / 输入视频每秒 / 输入图片每张；原任务的输入素材重新计费（图片前 5 张免费），费用在原任务之外单独收取':
        'Regenerates a 768P video produced by MiniMax-H3 into 2K; prices are output video per second / input video per second / input image each; the original task inputs are billed again (first 5 images free), charged separately from the original task',
    '深度理解多模态上下文，生成结构化、语义更丰富的视频提示词；价格依次为输入 / 输出（元/百万 tokens）':
        'Deeply understands multimodal context and generates structured, semantically richer video prompts; prices are input / output (CNY per million tokens)',

    # ---- 图片模型 规格 / mdesc ----
    '1K / 2K / 4K · 文生图 + 编辑': '1K / 2K / 4K · text-to-image + editing',
    '1K / 2K / 4K · 高速版': '1K / 2K / 4K · high-speed',
    'Prompt 增强 · 元/百万 tokens': 'Prompt enhancement · CNY / M tokens',
    '标准版；价格依次为文本输入 / 图片输入 / 图片输出（元/百万 tokens）；输出尺寸可按宽高或面积档 + 长宽比指定；单张参考：1K 文生图 ¥0.1430、2K ¥0.1531、4K ¥0.2261（5 折后）':
        'Standard version; prices are text input / image input / image output (CNY per million tokens); output size can be set by width and height or by area tier plus aspect ratio; per-image reference: 1K text-to-image ¥0.1430, 2K ¥0.1531, 4K ¥0.2261 (after the 50% discount)',
    '极速版，参数与限制与标准版相同；价格依次为文本输入 / 图片输入 / 图片输出（元/百万 tokens）；单张参考：1K ¥0.2319、2K ¥0.2380、4K ¥0.4275（5 折后）':
        'High-speed version with the same parameters and limits as the standard version; prices are text input / image input / image output (CNY per million tokens); per-image reference: 1K ¥0.2319, 2K ¥0.2380, 4K ¥0.4275 (after the 50% discount)',
    '单独调用 MiniMax-H3-Image 的 Prompt 增强，同步返回增强后的 prompt，不生成图片；输入价格 ¥15 / 百万 tokens':
        'Calls MiniMax-H3-Image prompt enhancement on its own, returning the enhanced prompt synchronously without generating an image; input price ¥15 per million tokens',

    # ---- 语音模型 规格 / mdesc ----
    '元/万字符 · 同步 + 异步': 'CNY / 10k chars · sync + async',
    '元/小时 · 流式': 'CNY / hour · streaming',
    '新一代语音 HD 模型，情绪渲染融合语气词；支持音量、语调、语速调整与混音，支持比特率、采样率与音频时长 / 大小返回参数；适用于短文本快速合成':
        'New-generation HD speech model that blends emotion rendering with filler words; supports volume, pitch and speed control plus mixing, as well as bitrate, sample rate and audio duration / size return parameters; suited to fast short-text synthesis',
    '新一代语音 Turbo 模型，速度更快、成本更低；接口能力与 HD 版一致':
        'New-generation Turbo speech model: faster and cheaper, with the same API capabilities as the HD version',
    '上一代 HD，极致音质与韵律表现；官方 models-intro 归入历史模型折叠区，faq/models 仍列为可用':
        'Previous-generation HD with top-tier audio quality and prosody; models-intro files it under historical models while faq/models still lists it as available',
    '上一代 Turbo，音质优异、超低时延；官方 models-intro 归入历史模型折叠区，faq/models 仍列为可用':
        'Previous-generation Turbo with excellent audio quality and ultra-low latency; models-intro files it under historical models while faq/models still lists it as available',
    '更早一代 HD，韵律与稳定性出色，复刻相似度与音质表现突出':
        'Earlier-generation HD with strong prosody and stability, and outstanding cloning similarity and audio quality',
    '更早一代 Turbo，小语种能力增强':
        'Earlier-generation Turbo with improved low-resource language capability',
    '语音识别 ASR：音频转文本，支持流式返回、说话人分离与字幕（srt / vtt）导出，可用于会议纪要、播客 / 视频转写、内容审核、通话质检':
        'Speech recognition (ASR): audio to text with streaming responses, speaker diarization and subtitle (srt / vtt) export; useful for meeting notes, podcast / video transcription, content moderation and call QA',

    # ---- 工具与资源包 mdesc ----
    '服务端工具：联网搜索，模型在服务端自动执行搜索并基于结果作答；¥0.03 / 次':
        'Server-side tool: web search — the model runs the search server-side and answers from the results; ¥0.03 per call',
    '通过 M Plan MCP 插件或工具自带的视觉接口调用；¥0.025 / 次；M Plan 调用按按量价格扣减套餐额度，额度耗尽后由已购积分补充':
        'Called through the M Plan MCP plugin or a tool\'s built-in vision interface; ¥0.025 per call; M Plan calls deduct the plan allowance at the pay-as-you-go price, and the balance is topped up from purchased credits once the allowance is exhausted',
    '音色设计：基于声音描述 prompt 生成音色（voice_id），可用于同步 / 异步语音合成；生成时不收费，首次合成时计入；接口内试听按 ¥2.00 / 万字符计费':
        'Voice design: generates a voice (voice_id) from a text description prompt, usable with synchronous and asynchronous speech synthesis; not charged at creation, only when first used for synthesis; in-API audition is billed at ¥2.00 per 10k characters',
    '快速复刻：基于大语言模型的音色克隆，无需超长时长高质量原音频；复刻时不收费，首次合成时计入；试听字符按所选试听模型单价计费':
        'Voice cloning: LLM-based cloning that does not need long high-quality source audio; not charged at cloning time, only when first used for synthesis; audition characters are billed at the chosen audition model\'s price',
    '语音资源包 HD 系列三档（节省 10% / 15% / 20%），原价 ¥700 / ¥7,000 / ¥70,000；总字符数 200 万 / 2,000 万 / 2 亿；有效期 1 个月 / 3 个月 / 1 年；RPM 60 / 200 / 500，分别赠送 10 / 30 / 300 个快速克隆音色':
        'Speech resource pack, HD series, three tiers (saving 10% / 15% / 20%), list prices ¥700 / ¥7,000 / ¥70,000; total characters 2M / 20M / 200M; validity 1 month / 3 months / 1 year; RPM 60 / 200 / 500, each including 10 / 30 / 300 quick-clone voices',
    '语音资源包 Turbo 系列三档（节省 10% / 15% / 20%），原价 ¥400 / ¥4,000 / ¥40,000；总字符数 200 万 / 2,000 万 / 2 亿；有效期 1 个月 / 3 个月 / 1 年；余量不继承、到期清零':
        'Speech resource pack, Turbo series, three tiers (saving 10% / 15% / 20%), list prices ¥400 / ¥4,000 / ¥40,000; total characters 2M / 20M / 200M; validity 1 month / 3 months / 1 year; unused balance is not carried over and expires',

    # ---- 存量 / 已下线 mdesc ----
    '上一代视频模型；文生 / 图生视频：768P 6s ¥2.00、768P 10s ¥4.00、1080P 6s ¥3.50（元/视频）':
        'Previous-generation video model; text-to-video and image-to-video: 768P 6s ¥2.00, 768P 10s ¥4.00, 1080P 6s ¥3.50 (CNY per video)',
    '上一代图生视频模型；768P 6s ¥1.35、768P 10s ¥2.25、1080P 6s ¥2.31（元/视频）':
        'Previous-generation image-to-video model; 768P 6s ¥1.35, 768P 10s ¥2.25, 1080P 6s ¥2.31 (CNY per video)',
    '上一代视频模型；768P 6s ¥2.00、768P 10s ¥4.00、1080P 6s ¥3.50、512P 6s ¥0.60、512P 10s ¥1.00（元/视频）':
        'Previous-generation video model; 768P 6s ¥2.00, 768P 10s ¥4.00, 1080P 6s ¥3.50, 512P 6s ¥0.60, 512P 10s ¥1.00 (CNY per video)',
    '上一代图片生成模型，画面表现细腻，支持文生图与图生图；¥0.025 / 张':
        'Previous-generation image model with fine visual quality, supporting text-to-image and image-to-image; ¥0.025 per image',
    '上一代图片生成模型，手绘、卡通等画风增强；¥0.025 / 张':
        'Previous-generation image model with enhanced hand-drawn and cartoon styles; ¥0.025 per image',
    'M2.5 / M2.7 系列：2026-10-19 停止向新用户开放调用、2026-11-18 正式下线；M Plan 与 Token Plan 请求自 2026-10-19 起统一路由至 MiniMax-M3.1-Flash，原模型名保留为兼容入口':
        'M2.5 / M2.7 series: closed to new users on 2026-10-19 and fully retired on 2026-11-18; M Plan and Token Plan requests have been routed to MiniMax-M3.1-Flash since 2026-10-19, with the original model names kept as compatibility entries',
    '同上，M2.7 高速版；2026-11-18 正式下线':
        'Same as above, M2.7 high-speed variant; fully retired on 2026-11-18',
    '同上，M2.5 系列；2026-10-19 停止向新用户开放、2026-11-18 正式下线':
        'Same as above, M2.5 series; closed to new users on 2026-10-19 and fully retired on 2026-11-18',
    '同上，M2.5 高速版；2026-11-18 正式下线':
        'Same as above, M2.5 high-speed variant; fully retired on 2026-11-18',
    '已下线；官方未公布具体下线日期，建议迁移至 MiniMax-M4':
        'Retired; no specific retirement date is published — migrate to MiniMax-M4',
    '音乐模型已于 2026-08-20 下线，不再面向新用户提供服务，历史付费用户可继续调用现有 API；下线前单价 ¥1.0 / 首':
        'Music models were retired on 2026-08-20 and are no longer available to new users, though historical paying users can keep calling the existing API; the price before retirement was ¥1.0 per song',
    '同上，2026-08-20 下线；下线前单价 ¥1.0 / 首':
        'Same as above, retired on 2026-08-20; the price before retirement was ¥1.0 per song',
    '同上，翻唱模型，2026-08-20 下线':
        'Same as above, cover model, retired on 2026-08-20',
    '同上，免费版，2026-08-20 下线':
        'Same as above, free variant, retired on 2026-08-20',
    '同上，翻唱免费版，2026-08-20 下线':
        'Same as above, cover free variant, retired on 2026-08-20',
    '同上，2026-08-20 下线；下线前单价 ¥0.25 / 首':
        'Same as above, retired on 2026-08-20; the price before retirement was ¥0.25 per song',
    'MiniMax Audio / Music 3 开源模型': 'MiniMax Audio / open-source Music 3',

    # ---- 能力矩阵 ----
    '最难推理 / 长程编码': 'Hardest reasoning / long-horizon coding',
    'Agent / 工具调用': 'Agent / tool calling',
    '日常对话 / 写作': 'Chat / Writing',
    '高品质视频生成': 'High-quality video generation',
    '低成本批量视频': 'Low-cost batch video',
    '图片生成 / 编辑': 'Image generation / editing',
    '语音合成': 'Speech synthesis',
    '<span class="tag t-teal">思考不可关闭</span> <span class="tag t-green">effort 五档</span> <span class="mono-dim">1M 上下文</span>':
        '<span class="tag t-teal">Thinking cannot be disabled</span> <span class="tag t-green">5 effort tiers</span> <span class="mono-dim">1M context</span>',
    '<span class="tag t-teal">interleaved thinking</span> <span class="tag t-green">工具使用</span> <span class="mono-dim">Anthropic / OpenAI 兼容</span>':
        '<span class="tag t-teal">Interleaved thinking</span> <span class="tag t-green">Tool use</span> <span class="mono-dim">Anthropic / OpenAI compatible</span>',
    '<span class="tag t-green">¥1.00 / ¥4.00</span> <span class="mono-dim">思考深度可调</span>':
        '<span class="tag t-green">¥1.00 / ¥4.00</span> <span class="mono-dim">adjustable thinking depth</span>',
    '<span class="tag t-teal">最高 2K</span> <span class="tag t-green">4–15s</span> <span class="mono-dim">t2v / i2v / fl2v / ref</span>':
        '<span class="tag t-teal">Up to 2K</span> <span class="tag t-green">4-15s</span> <span class="mono-dim">t2v / i2v / fl2v / ref</span>',
    '<span class="tag t-green">¥0.16 / 秒起</span> <span class="mono-dim">480P / 768P</span>':
        '<span class="tag t-green">From ¥0.16 / s</span> <span class="mono-dim">480P / 768P</span>',
    '<span class="tag t-teal">1–16 张参考图</span> <span class="tag t-green">4K 限时 5 折</span> <span class="mono-dim">流式输出</span>':
        '<span class="tag t-teal">1-16 reference images</span> <span class="tag t-green">4K 50% off (limited time)</span> <span class="mono-dim">streaming output</span>',
    '<span class="tag t-teal">情绪渲染</span> <span class="tag t-green">异步 100 万字符</span> <span class="mono-dim">¥3.50 / ¥2.00 每万字符</span>':
        '<span class="tag t-teal">Emotion rendering</span> <span class="tag t-green">1M chars async</span> <span class="mono-dim">¥3.50 / ¥2.00 per 10k chars</span>',

    # ---- 徽章 ----
    '推荐': 'Rec', '弃用': 'Deprecated', '预览': 'Preview', '开源': 'OSS',
    'GA': 'GA', '正式版': 'GA', 'NEW': 'NEW', 'PRO': 'PRO',
}

TRANSLATE.update({
    "语言 / 视频 / 图片 / 语音全模态 · M4 / M4-Highspeed 旗舰 1M 上下文 · H3 视频最高 2K · Speech-2.8 语音 — 数据来源：<a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">定价概览</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">模型列表</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">模型概览</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">文本生成指南</a>（2026-12-15 同步）· 价格列直显官方人民币单价（不套 USD 阶梯档），推理 / 速度档位为编辑性估计（官方无分级格数）": "Language / video / image / speech — full multimodal lineup · M4 / M4-Highspeed flagship with 1M context · H3 video up to 2K · Speech-2.8 voice — Sources: <a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">pricing overview</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">model list</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">models intro</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">text generation guide</a> (synced 2026-12-15) · The price column shows official CNY prices verbatim (no USD tier ladder); reasoning / speed tiers are editorial estimates (no official grids)",
    "数据来源：<a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">MiniMax 定价概览</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">模型列表</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">模型概览</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">文本生成指南</a>（2026-12-15 同步）": "Sources: <a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">MiniMax pricing overview</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">model list</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">models intro</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">text generation guide</a> (synced 2026-12-15)",
    "MiniMax-M4 = 2.74T 原生多模态开源旗舰（1M 上下文）· M4-Highspeed = 2–3× 高速版（按量付费）· DeepSeek-Flash = DeepSeek V4.1 Flash 三方模型（峰谷计价）· -M3.1-Flash = 上一代 Frontier Coding（思考深度可调）· MiniMax-H3 = 2K 视频旗舰 · -Lite = 低成本批量 · speech-2.8-hd / -turbo = 语音合成 · 价格为人民币（元）官方单价 · M2.5 / M2.7 系列 2026-11-18 下线、音乐模型 2026-08-20 下线": "MiniMax-M4 = 2.74T native multimodal open-source flagship (1M context) · M4-Highspeed = 2–3× faster variant (pay-as-you-go only) · DeepSeek-Flash = DeepSeek V4.1 Flash third-party model (peak/off-peak pricing) · -M3.1-Flash = previous Frontier Coding (adjustable thinking depth) · MiniMax-H3 = 2K video flagship · -Lite = low-cost batch · speech-2.8-hd / -turbo = speech synthesis · prices are official CNY unit prices · M2.5 / M2.7 series retired 2026-11-18, music models retired 2026-08-20",
    "六款语言模型（含 1 款三方）均为 1,000,000 tokens 上下文；官方模型深度思考默认开启且不可关闭（传 thinking.type=disabled 或 effort=none 返回 400），只能通过 effort 档位调节深度；DeepSeek-Flash 思考可开关；价格单位为元 / 百万 tokens（依次为输入 / 输出 / 缓存读取）": "All six language models (including one third-party model) have a 1,000,000-token context; official models enable thinking by default and cannot disable it (thinking.type=disabled or effort=none returns 400) — adjust depth via effort only; DeepSeek-Flash can toggle thinking; prices are CNY per million tokens (input / output / cache read)",
    "MiniMax-M4 高速版：同等效果，输出速度约 2–3 倍，仅对按量付费开放；effort 五档（默认 max）、思考不可关闭；输出上限官方未公布": "MiniMax-M4 Highspeed: same quality with roughly 2–3× output speed, pay-as-you-go only; effort has five levels (default max), thinking cannot be disabled; max output not published",
    "保留部分领域最前沿能力的内部模型；仅支持 Anthropic Messages API 与 OpenAI Responses API，思考块返回摘要与多轮加密回放块；effort 五档（默认 max）、思考不可关闭；输出上限官方未公布": "Internal model retaining frontier capabilities in some domains; supports only the Anthropic Messages API and OpenAI Responses API; thinking blocks return summaries plus encrypted replay blocks; effort has five levels (default max), thinking cannot be disabled; max output not published",
    "DeepSeek V4.1 Flash（1214）三方模型，1M 上下文与图文输入；思考可开关（默认开启，effort 默认 high）；峰谷计价：北京时间工作日 09:00–12:00、14:00–18:00 高峰，其余时段及周末/法定节假日空闲半价": "DeepSeek V4.1 Flash (1214) third-party model with 1M context and text/image input; thinking can be toggled (on by default, default effort high); peak/off-peak pricing: Beijing-time weekdays 09:00–12:00 and 14:00–18:00 are peak, all other periods plus weekends/Chinese public holidays are off-peak at half price",
    "<span class=\"mono-dim\">高峰 ¥2.00 / ¥8.00 / ¥0.04</span><br><span class=\"mono-dim\">空闲 ¥1.00 / ¥4.00 / ¥0.02</span>": "<span class=\"mono-dim\">Peak ¥2.00 / ¥8.00 / ¥0.04</span><br><span class=\"mono-dim\">Off-peak ¥1.00 / ¥4.00 / ¥0.02</span>",
})

TRANSLATE.update({
    "语言 / 视频 / 图片 / 语音全模态 · M4 / M4-Highspeed 旗舰 1M 上下文 · H3 视频最高 2K · Speech-2.8 语音 — 数据来源：<a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">定价概览</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">模型列表</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">模型概览</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">文本生成指南</a>（2026-12-21 同步）· 价格列直显官方人民币单价（不套 USD 阶梯档），推理 / 速度档位为编辑性估计（官方无分级格数）": "Language / video / image / speech — full multimodal lineup · M4 / M4-Highspeed flagship with 1M context · H3 video up to 2K · Speech-2.8 voice — Sources: <a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">pricing overview</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">model list</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">models intro</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">text generation guide</a> (synced 2026-12-21) · The price column shows official CNY prices verbatim (no USD tier ladder); reasoning / speed tiers are editorial estimates (no official grids)",
    "数据来源：<a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">MiniMax 定价概览</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">模型列表</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">模型概览</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">文本生成指南</a>（2026-12-21 同步）": "Sources: <a href=\"https://platform.minimax.cn/docs/pricing/overview\" target=\"_blank\" rel=\"noopener noreferrer\">MiniMax pricing overview</a> · <a href=\"https://platform.minimax.cn/docs/faq/models\" target=\"_blank\" rel=\"noopener noreferrer\">model list</a> · <a href=\"https://platform.minimax.cn/docs/guides/models-intro\" target=\"_blank\" rel=\"noopener noreferrer\">models intro</a> · <a href=\"https://platform.minimax.cn/docs/guides/text-generation\" target=\"_blank\" rel=\"noopener noreferrer\">text generation guide</a> (synced 2026-12-21)",
    "01 系列历史文生视频模型（720P 6s，兼容保留）；¥3.00 / 视频": "01-series legacy text-to-video model (720P 6s, retained for compatibility); ¥3.00 / video",
    "01 系列历史图生视频模型（720P 6s，兼容保留）；¥3.00 / 视频": "01-series legacy image-to-video models (720P 6s, retained for compatibility); ¥3.00 / video",
    "01 系列历史主体参考视频生成模型（720P 6s，兼容保留）；¥4.50 / 视频": "01-series legacy subject-reference video generation model (720P 6s, retained for compatibility); ¥4.50 / video",
})

MISSING = []


def tr(s):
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
        'zh': {'href': 'minimax-model-userguide.html', 'label': '中'},
        'en': {'href': 'minimax-model-userguide-en.html', 'label': 'EN'},
    }
    for k in ('title', 'eyebrow', 'h1', 'hero_desc', 'footer_title', 'footer_rules',
              'footer_sources'):
        meta[k] = tr(meta[k])
    for s in meta['stats']:
        s['label'] = tr(s['label'])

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

    json.dump(data, open(DST, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'wrote {DST}')
    if MISSING:
        print(f'!! 以下 {len(MISSING)} 条中文未翻译（请补充 TRANSLATE）:')
        for m in sorted(set(MISSING)):
            print('  -', m)
        sys.exit(1)
    print('全部中文已翻译')


if __name__ == '__main__':
    main()
