"""【Moonshot Kimi 专用】抓取 platform.kimi.ai 文档页并解析为结构化文本 / JSON。

用法:
    python scripts/kimi/fetch_docs.py models pricing/chat api/models-overview -o _g_kimi/
    python scripts/kimi/fetch_docs.py pricing/chat -o _g_kimi/ --json
    python scripts/kimi/fetch_docs.py models --md-only

说明:
    - platform.kimi.ai 可直连（2026-12-07 实测），无需代理
    - 文档站是 Mintlify + RSC：**`.md` 版里 DocTable 表格会被剥空**
      （渲染成 `<table><thead><tr /></thead><tbody /></table>`），价格数值拿不到；
      必须抓 HTML 版，从 RSC payload 的 `_jsx(DocTable,{...rows:[[...]]})` 里解析，
      本脚本的 parse_doc_table() 负责还原 columns / rows 纯文本
    - models / api/models-overview 用的是普通 Markdown 管道表，md 版完整，
      由 parse_md_tables() 解析
    - HTML 缓存到 <out>/<slug>.html，md 存 <slug>.md，结构化文本存 <slug>.txt；
      已存在且通过有效性校验的文件自动跳过（断点续跑）
    - 失败项不中断，结束列出可重跑项

示例:
    python scripts/kimi/fetch_docs.py pricing/chat -o _g_kimi/ --json
"""
import json
import os
import re
import sys

BASE = 'https://platform.kimi.ai/docs/'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')

OPEN, CLOSE = '([{', ')]}'


# ---------- 抓取 ----------

def fetch(url, max_tries=3, timeout=40):
    """直连抓取，返回 (ok, text)。响应无 charset 时用 content.decode('utf-8')。"""
    import requests
    last = ''
    for _ in range(max_tries):
        try:
            r = requests.get(url, headers={'User-Agent': UA}, timeout=timeout)
            if r.status_code != 200:
                last = f'HTTP {r.status_code}'
                continue
            return True, r.content.decode('utf-8', 'replace')
        except Exception as e:            # 网络异常重试
            last = str(e)
    print(f'  抓取失败 {url}: {last}', flush=True)
    return False, ''


def html_valid(text):
    """HTML 有效性：>50KB 且含 kimi 标识与表格载体（<table> 或 RSC DocTable）"""
    return (len(text) > 50000 and 'kimi' in text.lower()
            and ('<table' in text or 'DocTable' in text or 'rows:[' in text))


def md_valid(text):
    """md 有效性：含标题与管道表"""
    return len(text) > 500 and '|' in text and text.lstrip().startswith('>')


def slug_of(path):
    return re.sub(r'[^a-z0-9]+', '_', path.lower()).strip('_') or 'page'


# ---------- RSC DocTable 解析 ----------

def _balanced(s, i):
    """s[i] 是开括号，返回 (括号内内容, 右括号后的下标)。跳过反引号/引号字符串。"""
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c in '`"\'':
            q, j = c, j + 1
            while j < n:
                if s[j] == '\\':
                    j += 2
                    continue
                if s[j] == q:
                    break
                j += 1
        elif c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], n


def _split_top(s):
    """按顶层逗号切分数组/对象内容"""
    items, depth, start, j, n = [], 0, 0, 0, len(s)
    while j < n:
        c = s[j]
        if c in '`"\'':
            q, j = c, j + 1
            while j < n:
                if s[j] == '\\':
                    j += 2
                    continue
                if s[j] == q:
                    break
                j += 1
        elif c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth -= 1
        elif c == ',' and depth == 0:
            items.append(s[start:j])
            start = j + 1
        j += 1
    tail = s[start:]
    if tail.strip():
        items.append(tail)
    return [x.strip() for x in items if x.strip()]


def _cell_text(raw):
    """单元格 JSX/字符串 → 纯文本。
    - `` `文本` `` → 文本
    - `_jsx(_components.a,{href:...,children:`id`})` → id
    - `_jsx(Tooltip,{tip:...,children:`Cached Input`})` → Cached Input
    """
    raw = raw.strip()
    if raw.startswith('`') and raw.endswith('`') and len(raw) >= 2:
        return raw[1:-1]
    m = re.search(r'children:\s*`((?:[^`\\]|\\.)*)`', raw)
    if m:
        return m.group(1)
    parts = re.findall(r'`((?:[^`\\]|\\.)*)`', raw)
    if parts:
        return parts[-1]
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', raw)).strip()


def _field(obj, name):
    """从对象文本里取 name 字段的原始值（支持字符串 / JSX / 嵌套结构）"""
    m = re.search(r'\b' + re.escape(name) + r':\s*', obj)
    if not m:
        return None
    i = m.end()
    if i >= len(obj):
        return None
    if obj[i] in OPEN:
        return _balanced(obj, i)[0]
    # `_jsx(Tooltip,{...})` 这类函数调用：连同调用名一起取平衡括号
    call = re.match(r'[A-Za-z_$][\w$.]*\s*\(', obj[i:])
    if call:
        return obj[i:i + call.end() - 1] + _balanced(obj, i + call.end() - 1)[0] + ')'
    j = i
    while j < len(obj) and obj[j] not in ',}':
        if obj[j] in '`"\'':
            q = obj[j]
            j += 1
            while j < len(obj) and obj[j] != q:
                j += 2 if obj[j] == '\\' else 1
        j += 1
    return obj[i:j].strip()


def parse_doc_table(html):
    """从 HTML 的 RSC payload 解析全部 DocTable。

    返回 [{'groups': [...], 'columns': [...], 'rows': [[...], ...]}]
    """
    tables = []
    for m in re.finditer(r'DocTable,\s*\{', html):
        start = m.end() - 1
        obj, _ = _balanced(html, start)
        cols_raw = _field(obj, 'columns')
        rows_raw = _field(obj, 'rows')
        if not cols_raw or not rows_raw:
            continue
        columns = []
        for item in _split_top(cols_raw):
            title = _field(item, 'title')
            columns.append(_cell_text(title) if title else '')
        rows = []
        for row in _split_top(rows_raw):
            if not row.startswith('['):
                continue
            cells, _ = _balanced(row, 0)
            rows.append([_cell_text(c) for c in _split_top(cells)])
        groups = []
        grp_raw = _field(obj, 'groups')
        if grp_raw:
            for g in _split_top(grp_raw):
                t = _field(g, 'title')
                if t:
                    groups.append(_cell_text(t))
        tables.append({'groups': groups, 'columns': columns, 'rows': rows})
    return tables


# ---------- Markdown 管道表解析 ----------

def parse_md_tables(md):
    """解析 md 里的管道表，返回 [{'columns': [...], 'rows': [[...], ...]}]"""
    tables, cur = [], None
    for line in md.splitlines():
        s = line.strip()
        if s.startswith('|') and s.endswith('|'):
            cells = [c.strip() for c in s.strip('|').split('|')]
            if all(re.fullmatch(r':?-{2,}:?', c) for c in cells):
                continue                      # 分隔行
            if cur is None:
                cur = {'columns': cells, 'rows': []}
            else:
                cur['rows'].append(cells)
        else:
            if cur:
                tables.append(cur)
                cur = None
    if cur:
        tables.append(cur)
    return tables


# ---------- 输出 ----------

def to_text(md, doc_tables):
    out = []
    if md:
        for line in md.splitlines():
            s = line.strip()
            if s.startswith('#'):
                out.append('\n' + s)
            elif s.startswith('|'):
                out.append('ROW: ' + ' | '.join(c.strip() for c in s.strip('|').split('|')))
    for i, t in enumerate(doc_tables):
        out.append(f'\nH3: [DocTable {i + 1}] ' + ' / '.join(t['groups']))
        out.append('ROW: ' + ' | '.join(t['columns']))
        for r in t['rows']:
            out.append('ROW: ' + ' | '.join(r))
    return '\n'.join(x for x in out if x.strip())


def main():
    args = sys.argv[1:]
    targets, out, want_json, md_only = [], '_g_kimi', False, False
    i = 0
    while i < len(args):
        a = args[i]
        if a == '-o':
            out = args[i + 1]
            i += 2
        elif a == '--json':
            want_json = True
            i += 1
        elif a == '--md-only':
            md_only = True
            i += 1
        else:
            targets.append(a)
            i += 1
    if not targets:
        raise SystemExit(__doc__)

    os.makedirs(out, exist_ok=True)
    failed = []
    for path in targets:
        path = path.strip('/')
        url = path if path.startswith('http') else BASE + path
        slug = slug_of(path)
        html_path = os.path.join(out, slug + '.html')
        md_path = os.path.join(out, slug + '.md')

        html = ''
        if not md_only:
            if os.path.exists(html_path) and html_valid(open(html_path, encoding='utf-8').read()):
                html = open(html_path, encoding='utf-8').read()
                print(f'{path}: HTML 命中缓存 {html_path}', flush=True)
            else:
                ok, html = fetch(url)
                if not ok or not html_valid(html):
                    print(f'{path}: HTML 无效（{len(html)} bytes）', flush=True)
                    failed.append(path)
                    continue
                open(html_path, 'w', encoding='utf-8').write(html)
                print(f'{path}: {html_path} ({len(html)} bytes)', flush=True)

        ok, md = fetch(url + '.md')
        if ok and md_valid(md):
            open(md_path, 'w', encoding='utf-8').write(md)
            print(f'{path}: {md_path} ({len(md)} bytes)', flush=True)
        else:
            md = ''
            print(f'{path}: md 不可用（表格可能被剥空，仅用 HTML）', flush=True)

        doc_tables = parse_doc_table(html) if html else []
        md_tables = parse_md_tables(md) if md else []
        text = to_text(md, doc_tables)
        txt_path = os.path.join(out, slug + '.txt')
        open(txt_path, 'w', encoding='utf-8').write(text)
        print(f'{path}: {txt_path}（DocTable {len(doc_tables)} 张 · md 表 {len(md_tables)} 张 · '
              f'{sum(len(t["rows"]) for t in doc_tables)} 行）', flush=True)

        if want_json:
            js_path = os.path.join(out, slug + '.tables.json')
            json.dump({'path': path, 'url': url,
                       'doc_tables': doc_tables, 'md_tables': md_tables},
                      open(js_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
            print(f'{path}: {js_path}', flush=True)

    if failed:
        print('可重跑: ' + ' '.join(failed))
        sys.exit(1)


if __name__ == '__main__':
    main()
