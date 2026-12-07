"""【MiniMax 专用】抓取 platform.minimax.cn 文档页并解析为结构化文本 / JSON。

用法:
    python scripts/minimax/fetch_docs.py pricing/overview faq/models guides/models-intro -o _g_minimax/
    python scripts/minimax/fetch_docs.py pricing/overview -o _g_minimax/ --json
    python scripts/minimax/fetch_docs.py faq/models --md-only

说明:
    - platform.minimax.cn 可直连（2026-12-07 实测），无需代理
    - 与 Kimi 相反：**`.md` 版表格是完整的**（Markdown 管道表 + 内嵌 HTML `<table>` 都在），
      直接解析 md 即可拿到全部价格与规格，无需解析 HTML 的 RSC payload
    - 关键坑：视频 / 图片「单张生成费用参考」等表是**内嵌 HTML `<table>`**（带 `rowSpan` /
      `colSpan` 与 `<br>` 换行），且大量表格包在 `> [accordion]` / `> [tab]` 引用块里，
      本脚本的 unwrap_blockquote() + parse_html_tables() 负责还原为规整二维表
    - HTML 缓存到 <out>/<slug>.html，md 存 <slug>.md，结构化文本存 <slug>.txt；
      已存在且通过有效性校验的文件自动跳过（断点续跑）
    - 失败项不中断，结束列出可重跑项

示例:
    python scripts/minimax/fetch_docs.py pricing/overview -o _g_minimax/ --json
"""
import json
import os
import re
import sys
from html.parser import HTMLParser

BASE = 'https://platform.minimax.cn/docs/'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')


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
        except Exception as e:
            last = str(e)
    print(f'  抓取失败 {url}: {last}', flush=True)
    return False, ''


def md_valid(text):
    return len(text) > 500 and '|' in text


def html_valid(text):
    return len(text) > 50000 and 'minimax' in text.lower()


def slug_of(path):
    return re.sub(r'[^a-z0-9]+', '_', path.lower()).strip('_') or 'page'


# ---------- 引用块展开 ----------

def unwrap_blockquote(text):
    """去掉每行开头的 `>`（accordion / tab 引用块里的表格需要先展开）"""
    out = []
    for line in text.splitlines():
        s = line.lstrip()
        while s.startswith('>'):
            s = s[1:].lstrip()
        out.append(s)
    return '\n'.join(out)


# ---------- Markdown 管道表 ----------

def parse_md_tables(md):
    """解析 md 里的管道表（含引用块内），返回 [{'columns': [...], 'rows': [[...], ...]}]"""
    tables, cur = [], None
    for line in unwrap_blockquote(md).splitlines():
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


# ---------- 内嵌 HTML table（含 rowSpan / colSpan）----------

class _TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.cur, self.row, self.cell = [], None, None, None
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'table':
            self.depth += 1
            if self.depth == 1:
                self.cur = []
        elif tag == 'tr' and self.cur is not None:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = {'text': '', 'rowspan': int(a.get('rowspan', 1) or 1),
                         'colspan': int(a.get('colspan', 1) or 1)}
        elif tag == 'br' and self.cell is not None:
            self.cell['text'] += ' '

    def handle_endtag(self, tag):
        if tag == 'table':
            if self.depth == 1 and self.cur is not None:
                self.tables.append(self.cur)
                self.cur = None
            self.depth = max(0, self.depth - 1)
        elif tag == 'tr' and self.row is not None and self.cur is not None:
            self.cur.append(self.row)
            self.row = None
        elif tag in ('td', 'th') and self.cell is not None and self.row is not None:
            self.row.append(self.cell)
            self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell['text'] += data


def _clean(text):
    text = text.replace('\\', ' ')
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def _expand(rows):
    """按 rowSpan / colSpan 展开为规整二维表"""
    grid = []
    for r, row in enumerate(rows):
        while len(grid) <= r:
            grid.append([])
        c = 0
        for cell in row:
            while c < len(grid[r]) and grid[r][c] is not None:
                c += 1
            for dr in range(cell['rowspan']):
                rr = r + dr
                while len(grid) <= rr:
                    grid.append([])
                for dc in range(cell['colspan']):
                    cc = c + dc
                    while len(grid[rr]) <= cc:
                        grid[rr].append(None)
                    grid[rr][cc] = _clean(cell['text'])
            c += cell['colspan']
    return [[('' if v is None else v) for v in row] for row in grid]


def parse_html_tables(text):
    """解析内嵌 HTML <table>，返回 [{'columns': [...], 'rows': [[...], ...]}]"""
    out = []
    for m in re.finditer(r'<table.*?</table>', unwrap_blockquote(text), re.S):
        p = _TableParser()
        p.feed(m.group(0))
        for rows in p.tables:
            if not rows:
                continue
            grid = _expand(rows)
            if not grid:
                continue
            out.append({'columns': grid[0], 'rows': grid[1:]})
    return out


# ---------- 输出 ----------

def to_text(md, md_tables, html_tables):
    out = []
    for line in unwrap_blockquote(md).splitlines():
        s = line.strip()
        if s.startswith('#'):
            out.append('\n' + s)
    for i, t in enumerate(md_tables):
        out.append(f'\nH3: [md table {i + 1}]')
        out.append('ROW: ' + ' | '.join(t['columns']))
        for r in t['rows']:
            out.append('ROW: ' + ' | '.join(r))
    for i, t in enumerate(html_tables):
        out.append(f'\nH3: [html table {i + 1}]')
        out.append('ROW: ' + ' | '.join(t['columns']))
        for r in t['rows']:
            out.append('ROW: ' + ' | '.join(r))
    return '\n'.join(x for x in out if x.strip())


def main():
    args = sys.argv[1:]
    targets, out, want_json, md_only = [], '_g_minimax', False, False
    i = 0
    while i < len(args):
        a = args[i]
        if a == '-o':
            out = args[i + 1]; i += 2
        elif a == '--json':
            want_json = True; i += 1
        elif a == '--md-only':
            md_only = True; i += 1
        else:
            targets.append(a); i += 1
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

        if not md_only:
            if os.path.exists(html_path) and html_valid(open(html_path, encoding='utf-8').read()):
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
        if not ok or not md_valid(md):
            print(f'{path}: md 不可用', flush=True)
            failed.append(path)
            continue
        open(md_path, 'w', encoding='utf-8').write(md)
        print(f'{path}: {md_path} ({len(md)} bytes)', flush=True)

        md_tables = parse_md_tables(md)
        html_tables = parse_html_tables(md)
        txt_path = os.path.join(out, slug + '.txt')
        open(txt_path, 'w', encoding='utf-8').write(to_text(md, md_tables, html_tables))
        print(f'{path}: {txt_path}（md 表 {len(md_tables)} 张 · html 表 {len(html_tables)} 张 · '
              f'{sum(len(t["rows"]) for t in md_tables + html_tables)} 行）', flush=True)

        if want_json:
            js_path = os.path.join(out, slug + '.tables.json')
            json.dump({'path': path, 'url': url,
                       'md_tables': md_tables, 'html_tables': html_tables},
                      open(js_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
            print(f'{path}: {js_path}', flush=True)

    if failed:
        print('可重跑: ' + ' '.join(failed))
        sys.exit(1)


if __name__ == '__main__':
    main()
