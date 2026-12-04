"""渲染器：site.json + data/<厂商>(-en).json + index.template.html → 根目录 index.html + assets/guide-data.<lang>.js

用法（任意目录执行均可，输出路径按项目根目录自动推导）:
    python render_index.py            # 渲染 index.html 与 zh/en 数据包，并做结构校验
    python render_index.py --check    # 只比对：生成结果与磁盘文件不一致时退出 1（不写盘）

为什么这样设计:
    - 旧版 index.html 用 iframe 嵌套五个厂商页：外层 hero + Tab + 内层吸顶导航层层叠加，
      首屏留给模型数据的高度不足一半，且存在双滚动条、跨厂商无法检索等问题。
    - 新版不再嵌套页面，而是直接复用 render_guide.py 的单元格渲染器（CELL_RENDERERS）
      把每个厂商的 sections 预渲染为 HTML 片段，与检索索引一起打包成 assets/guide-data.<lang>.js；
      index.html 只是一层外壳（顶栏 + 侧栏 + 内容区），按语言懒加载数据包后原生渲染。
      因此独立页与聚合页的单元格输出逐字节同源，改档位/标签只改 render_guide.py 一处。
    - 外壳的厂商清单、logo、中英文案、SEO 字段全部抽到 assets/site.json；
      统计数字（Models / Vendors / Max context）从 data JSON 汇总后注入，不再靠正则回写。
    - 数据包用 <script> 注入而非 fetch，file:// 直接打开 index.html 同样可用；
      文件名带内容哈希版本参数（?v=），数据更新后浏览器缓存自动失效。
"""
import hashlib, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)                                     # .claude/skills/model-guide
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SKILL_DIR)))   # 项目根
DATA_DIR = os.path.join(SKILL_DIR, 'data')
SITE_JSON = os.path.join(SKILL_DIR, 'assets', 'site.json')
TEMPLATE = os.path.join(SKILL_DIR, 'assets', 'index.template.html')
GUIDE_TEMPLATE = os.path.join(SKILL_DIR, 'assets', 'guide.template.html')
SHARED_CSS = os.path.join(SKILL_DIR, 'assets', 'shared.css.part')   # 与独立页共用的样式
OUT_INDEX = os.path.join(ROOT, 'index.html')
OUT_ASSETS = os.path.join(ROOT, 'assets')
LANGS = ('zh', 'en')

sys.path.insert(0, HERE)
import render_guide as rg            # noqa: E402  复用单元格渲染器 / 图例 / 档位映射
from check_html import TagChecker, check_tables   # noqa: E402

MODEL_LABELS = ('收录模型', 'Models')
CTX_LABELS = ('最大上下文', 'Max context')
NUM_RE = re.compile(r'([0-9]+(?:\.[0-9]+)?)\s*([MK]?)', re.I)


def parse_num(s):
    """'83'/'69+'/'1.05M'/'10M'/'200K' → 归一数值（无单位按 1）"""
    m = NUM_RE.match(str(s).replace('+', '').replace(',', '').strip())
    if not m:
        return None
    u = m.group(2).upper()
    return float(m.group(1)) * (1e6 if u == 'M' else 1e3 if u == 'K' else 1)


def stat_of(meta, labels):
    return next((s for s in meta.get('stats', []) if s['label'] in labels), None)


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def strip_tags(s):
    return html.unescape(re.sub(r'<[^>]+>', '', str(s))).strip()


def esc(s):
    return html.escape(str(s), quote=True)


# ===== 统计汇总（口径与 README / 旧 sync_index_stats.py 一致）=====

def compute_stats(site, data_zh):
    """Vendors = 注册厂商数；Models = Σ 收录模型 向下取整到 10 + '+'；Max context = 数值最大者原始串"""
    total, ctx = 0, None
    for v in site['vendors']:
        meta = data_zh[v['key']]['meta']
        m, c = stat_of(meta, MODEL_LABELS), stat_of(meta, CTX_LABELS)
        total += int(parse_num(m['num']) or 0) if m else 0
        cv = parse_num(c['num']) if c else None
        if cv is not None and (ctx is None or cv > ctx[0]):
            ctx = (cv, c['num'])
    return {'models': f'{(total // 10) * 10}+', 'vendors': str(len(site['vendors'])),
            'ctx': ctx[1] if ctx else '—', 'models_exact': total}


def fill(s, stats):
    return s.replace('{models}', stats['models']).replace('{vendors}', stats['vendors']).replace('{ctx}', stats['ctx'])


# ===== 区块渲染（单元格复用 render_guide；行上附加 data-mid 供点击直达）=====

def sec_role(sec):
    kind = sec.get('kind', 'table')
    if kind in ('quick', 'raw'):
        return kind
    if sec.get('table_class') == 'rules':
        return 'rules'
    if sec.get('table_class') == 'deprecated':
        return 'retired'
    if sec['id'] == 'matrix':
        return 'matrix'
    return 'models'


def unwrap(t, v):
    """逐格类型覆盖 {"t": ..., "v": ...} → (类型, 值)"""
    if isinstance(v, dict) and 't' in v:
        return v['t'], v['v']
    return t, v


def model_id_of(v):
    return v['id'] if isinstance(v, dict) else str(v)


def render_table(sec, role):
    cls = f' class="{sec["table_class"]}"' if sec.get('table_class') else ''
    out = ['<div class="table-panel">', f'<table{cls}>',
           '<thead>\n<tr>' + ''.join(f'<th>{c}</th>' for c in sec['columns']) + '</tr>\n</thead>', '<tbody>']
    for row in sec['rows']:
        tds, mid = [], None
        for i, (t, v) in enumerate(zip(sec['row_types'], row)):
            t, v = unwrap(t, v)
            if i == 0 and t == 'model_id' and role in ('models', 'retired'):
                mid = model_id_of(v)
            inner = rg.CELL_RENDERERS[t](v)
            td_cls = rg.TD_CLS.get(t)
            tds.append(f'<td class="{td_cls}">{inner}</td>' if td_cls else f'<td>{inner}</td>')
        attr = f' data-mid="{esc(mid)}"' if mid else ''
        out.append(f'<tr{attr}>\n' + '\n'.join(tds) + '\n</tr>')
    out.append('</tbody>\n</table>\n</div>')
    return '\n'.join(out)


def render_section(vk, sec, order):
    role = sec_role(sec)
    n = len(sec.get('rows') or sec.get('cards') or [])
    count = f'<span class="sec-n">{n}</span>' if role in ('models', 'retired') else ''
    out = [f'<section class="sec sec-{role}" id="{vk}-{sec["id"]}" style="--i:{min(order, 6)}">',
           f'<header class="sec-head"><span class="sec-ic">{rg.ic(sec["icon"])}</span>'
           f'<h2 class="sec-title">{sec["title"]}</h2>{count}</header>']
    if sec.get('desc'):
        out.append(f'<p class="sec-desc">{sec["desc"]}</p>')
    if role == 'quick':
        cards = [f'<button type="button" class="quick-card" data-go="{esc(strip_tags(c["model"]))}">'
                 f'<span class="quick-ic">{rg.ic(c["icon"])}</span>'
                 f'<span class="quick-task">{c["task"]}</span>'
                 f'<span class="quick-model">{c["model"]}</span>'
                 f'<svg class="ic quick-go"><use href="#i-arrow-right"/></svg></button>'
                 for c in sec['cards']]
        out.append('<div class="quick-grid">' + ''.join(cards) + '</div>')
    elif role == 'raw':
        out.append(sec['html'])
    else:
        out.append(render_table(sec, role))
    out.append('</section>')
    return '\n'.join(out)


# ===== 检索索引 =====

def index_section(vk, sec, role, lang):
    items = []
    title = strip_tags(sec['title'])
    base = {'v': vk, 's': sec['id'], 'sec': title}
    if role == 'quick':
        for r, c in enumerate(sec['cards']):
            items.append({**base, 'k': 'q', 'r': r, 'q': strip_tags(c['task']), 'm': strip_tags(c['model'])})
        return items
    if role not in ('models', 'retired', 'matrix'):
        return items
    types = sec['row_types']
    for r, row in enumerate(sec['rows']):
        cells = [unwrap(t, v) for t, v in zip(types, row)]
        if role == 'matrix':
            scene = next((v for t, v in cells if t == 'scene'), None)
            rec = next((model_id_of(v) for t, v in cells if t == 'model_id'), '')
            if scene:
                q = scene['text'] + (f' · {scene["note"]}' if scene.get('note') else '')
                items.append({**base, 'k': 'x', 'r': r, 'q': strip_tags(q), 'm': rec})
            continue
        if not cells or cells[0][0] != 'model_id':
            continue
        it = {**base, 'k': 'm', 'r': r, 'id': model_id_of(cells[0][1])}
        desc = next((v for t, v in cells if t == 'mdesc'), None)
        if desc:
            d = strip_tags(desc)
            it['d'] = d if len(d) <= 110 else d[:108].rstrip() + '…'
        tier = next((v for t, v in cells if t == 'tier'), None)
        if tier in rg.TIER_CLASS:
            it['tier'], it['tierLabel'] = rg.TIER_CLASS[tier], rg._L('tier', tier)
        # 弃用区条目，以及仍留在主表但已带弃用徽章的模型，检索时标 Retired 并降权
        badges = cells[0][1].get('badges', []) if isinstance(cells[0][1], dict) else []
        if role == 'retired' or any(b in ('弃用', 'Deprecated') for b in badges):
            it['dep'] = 1
        items.append(it)
    return items


# ===== 数据包 =====

def page_of(key, meta, lang):
    ls = meta.get('lang_switch') or {}
    if lang in ls:
        return ls[lang]['href']
    return f'{key}-model-userguide{"-en" if lang == "en" else ""}.html'


def build_bundle(site, datas, lang):
    rg.LANG = lang
    vendors, index, problems = [], [], []
    for v in site['vendors']:
        vk, data = v['key'], datas[v['key']]
        meta = data['meta']
        legend = ''
        if data.get('legend', 'default') == 'default':
            legend = rg.render_legend(rg.default_legend(**data.get('legend_overrides', {})))
        secs, nav = [], []
        for order, sec in enumerate(data['sections']):
            role = sec_role(sec)
            secs.append(render_section(vk, sec, order))
            if sec.get('nav'):
                item = {'id': sec['id'], 'label': strip_tags(sec['nav']), 'icon': sec['icon']}
                if role in ('models', 'retired'):
                    item['n'] = len(sec.get('rows', []))
                if role == 'retired':
                    item['retired'] = 1
                nav.append(item)
            index.extend(index_section(vk, sec, role, lang))
        frag = '\n'.join(secs)
        problems += [f'[{lang}/{vk}] {p}' for p in check_fragment(legend + frag)]
        vendors.append({
            'key': vk, 'title': meta['h1'], 'eyebrow': meta['eyebrow'], 'desc': meta['hero_desc'],
            'stats': meta.get('stats', []), 'updated': meta.get('footer_updated', ''),
            'rules': meta.get('footer_rules', ''), 'sources': meta.get('footer_sources', ''),
            'page': page_of(vk, meta, lang), 'legend': legend, 'nav': nav, 'html': frag,
        })
    payload = json.dumps({'lang': lang, 'vendors': vendors, 'index': index},
                         ensure_ascii=False, separators=(',', ':'))
    js = ('/* 由 .claude/skills/model-guide/scripts/render_index.py 生成，请勿手改 */\n'
          f'window.__ATLAS__=window.__ATLAS__||{{}};window.__ATLAS__["{lang}"]={payload};\n')
    return js, len(index), problems


def check_fragment(frag):
    """片段级结构校验：标签配对 + 表格列数（行带 data-mid，归一后交给 check_tables）"""
    c = TagChecker()
    c.feed(frag)
    c.close()
    errs = list(c.errors) + ([f'未闭合: {[t for t, _ in c.stack][:5]}'] if c.stack else [])
    return errs + check_tables(re.sub(r'<tr [^>]*>', '<tr>', frag))


# ===== 外壳 =====

def extract_sprite():
    tpl = open(GUIDE_TEMPLATE, encoding='utf-8').read()
    m = re.search(r'<svg width="0" height="0" style="position:absolute" aria-hidden="true">.*?</svg>', tpl, re.S)
    if not m:
        raise SystemExit('guide.template.html 中未找到 SVG 图标库')
    return m.group(0)


def build_shell(site, data_zh, stats, versions):
    lang0 = site.get('default_lang', 'en')
    i18n = {k: {lg: fill(v[lg], stats) for lg in v} for k, v in site['i18n'].items()}
    seo = {k: fill(v, stats) for k, v in site['seo'].items()}

    counts = {}
    for v in site['vendors']:
        m = stat_of(data_zh[v['key']]['meta'], MODEL_LABELS)
        counts[v['key']] = (m['num'] if m else '—', parse_num(m['num']) if m else 0)
    peak = max(c[1] for c in counts.values()) or 1

    brand_symbols, vnav, strip, compo, noscript = [], [], [], [], []
    for v in site['vendors']:
        k, name = v['key'], v['name'][lang0]
        num, val = counts[k]
        brand_symbols.append(f'    <symbol id="i-brand-{k}" viewBox="0 0 24 24"><path fill="currentColor" d="{v["logo"]}"/></symbol>')
        logo = f'<svg class="ic"><use href="#i-brand-{k}"/></svg>'
        vnav.append(f'      <a class="vend" href="#/{k}" data-vendor="{k}">'
                    f'<span class="vend-logo">{logo}</span><span class="vend-name" data-vname="{k}">{esc(name)}</span>'
                    f'<span class="vend-count">{esc(num)}</span>'
                    f'<span class="vend-bar"><i style="width:{max(val / peak * 100, 4):.1f}%"></i></span></a>')
        strip.append(f'    <a href="#/{k}" data-vendor="{k}">{logo}<span data-vname="{k}">{esc(name)}</span></a>')
        compo.append(f'        <a href="#/{k}" data-vendor="{k}" data-tip="{esc(v["name"]["en"])} · {esc(num)}" '
                     f'style="flex:{val:g}"></a>')
        noscript.append(f'<a href="{k}-model-userguide.html">{esc(v["name"]["zh"])}</a> / '
                        f'<a href="{k}-model-userguide-en.html">{esc(v["name"]["en"])} EN</a>')

    js_site = {
        'default_lang': lang0,
        'default_vendor': site.get('default_vendor', site['vendors'][0]['key']),
        'vendors': [{'key': v['key'], 'name': v['name']} for v in site['vendors']],
        'i18n': i18n,
        'bundles': versions,
        'fallback': ' · '.join(noscript),
    }
    ld = {
        '@context': 'https://schema.org', '@type': 'WebSite',
        'name': i18n['title']['en'], 'alternateName': seo['ld_name_zh'],
        'url': site['canonical'], 'inLanguage': ['en', 'zh-CN'], 'description': seo['ld_desc'],
    }
    repl = {
        'TITLE': esc(i18n['title'][lang0]),
        'META_DESC': esc(i18n['meta-desc'][lang0]),
        'KEYWORDS': esc(seo['keywords']),
        'CANONICAL': esc(site['canonical']),
        'OG_TITLE': esc(seo['og_title']),
        'OG_DESC': esc(seo['og_desc']),
        'TW_DESC': esc(seo['twitter_desc']),
        'LD_JSON': json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'),
        'SHARED_CSS': open(SHARED_CSS, encoding='utf-8').read().rstrip(),
        'SPRITE': extract_sprite(),
        'BRAND_SYMBOLS': '\n'.join(brand_symbols),
        'HOME_HREF': esc(site['home_href']),
        'STAT_MODELS': esc(stats['models']),
        'STAT_VENDORS': esc(stats['vendors']),
        'STAT_CTX': esc(stats['ctx']),
        'VENDOR_NAV': '\n'.join(vnav),
        'VENDOR_STRIP': '\n'.join(strip),
        'COMPOSITION': '\n'.join(compo),
        'NOSCRIPT': ' · '.join(noscript),
        'SITE_JSON': json.dumps(js_site, ensure_ascii=False).replace('</', '<\\/'),
    }
    tpl = open(TEMPLATE, encoding='utf-8').read()
    # 先内联共用样式，再统一替换其余占位符
    tpl = tpl.replace('{{SHARED_CSS}}', repl.pop('SHARED_CSS'))
    tpl = re.sub(r'\{\{T:([\w-]+)\}\}', lambda m: esc(i18n[m.group(1)][lang0]), tpl)
    for k, v in repl.items():
        tpl = tpl.replace('{{' + k + '}}', v)
    leftover = re.findall(r'\{\{[A-Z_:a-z-]+\}\}', tpl)
    if leftover:
        raise SystemExit(f'index 模板占位符未填充: {leftover}')
    return tpl


# ===== 主流程 =====

def build():
    site = load(SITE_JSON)
    datas = {lg: {} for lg in LANGS}
    for v in site['vendors']:
        k = v['key']
        datas['zh'][k] = load(os.path.join(DATA_DIR, f'{k}.json'))
        en = os.path.join(DATA_DIR, f'{k}-en.json')
        datas['en'][k] = load(en) if os.path.exists(en) else datas['zh'][k]
    registered = {v['key'] for v in site['vendors']}
    on_disk = {os.path.splitext(f)[0] for f in os.listdir(DATA_DIR)
               if f.endswith('.json') and not f.endswith('-en.json')}
    if on_disk - registered:
        print(f'!! data/ 中存在未在 site.json 注册的厂商：{sorted(on_disk - registered)}（不会出现在 index.html）')

    stats = compute_stats(site, datas['zh'])
    files, versions, problems = {}, {}, []
    for lg in LANGS:
        js, n_index, probs = build_bundle(site, datas[lg], lg)
        problems += probs
        versions[lg] = hashlib.sha1(js.encode('utf-8')).hexdigest()[:10]
        files[os.path.join(OUT_ASSETS, f'guide-data.{lg}.js')] = js
        print(f'bundle {lg}: {len(js) // 1024} KB · {n_index} 条检索索引 · v={versions[lg]}')
    shell = build_shell(site, datas['zh'], stats, versions)
    files[OUT_INDEX] = shell
    c = TagChecker()
    c.feed(shell)
    c.close()
    problems += [f'[index.html] {e}' for e in c.errors] + ([f'[index.html] 未闭合: {c.stack[:5]}'] if c.stack else [])
    print(f'stats: Models={stats["models"]}（加和 {stats["models_exact"]}） Vendors={stats["vendors"]} Max context={stats["ctx"]}')
    return files, problems


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    files, problems = build()
    for p in problems:
        print('结构错误:', p)
    if problems:
        return 1
    if '--check' in argv:
        stale = [p for p, s in files.items()
                 if not os.path.exists(p) or open(p, encoding='utf-8').read() != s]
        for p in stale:
            print(f'!! 需重新渲染: {os.path.relpath(p, ROOT)}')
        print('== index.html 与数据一致 ==' if not stale else '== 存在差异（运行 render_index.py 写回）==')
        return 1 if stale else 0
    os.makedirs(OUT_ASSETS, exist_ok=True)
    for p, s in files.items():
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(s)
        print(f'rendered: {os.path.relpath(p, ROOT)} ({len(s.encode("utf-8")) // 1024} KB)')
    print('OK: index.html 结构校验通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
