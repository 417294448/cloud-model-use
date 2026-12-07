"""【MiniMax 专用】官方价格表 → data/minimax.json 的差异报告与回填。

用法:
    python scripts/minimax/update_data.py --pricing _g_minimax/pricing_overview.tables.json
    python scripts/minimax/update_data.py --pricing ... --apply --date 2026-12-07

数据来源（由 scripts/minimax/fetch_docs.py 产出）:
    --pricing  pricing_overview.tables.json  （md 管道表 + 内嵌 HTML 表，均已展开 rowSpan）

规则:
    1. 单行价格模型（语言 / 图片 / 语音 / 工具 / Context-IR 等）：
       期望价格文本 = 官方该行全部价格单元格按顺序以 `¥` 前缀用 ` / ` 连接；
       data 的 price 单元格（raw）与之不一致即报告，`--apply` 直接重建该 raw 单元格
    2. 多行价格模型（视频 H3 系列的 2K / 768P 等多档规格）：
       只做漂移检查——官方出现的每个价格数值必须能在该模型行的价格单元格或说明列里找到；
       **不自动回填**（多档规格需人工组织文案）
    3. 官方价格表里没有的模型（如已下线的 M2.x / music-*）跳过
    4. 编辑字段（说明、推理/速度估计、规格列）一律不动

--apply 时写回 data/minimax.json，并在有变更时把记录追加到 diff/<date>.md 的
`## MiniMax` 分节（同一天已有该分节则追加到分节末尾）。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SKILL_DIR)))

DEFAULT_DATA = os.path.join(SKILL_DIR, 'data', 'minimax.json')
PRICE_CELL_RE = re.compile(r'^¥?\s*\d+(?:\.\d+)?$')
NUM_RE = re.compile(r'\d+(?:\.\d+)?')
TAG_RE = re.compile(r'<[^>]+>')
STRIKE_RE = re.compile(r'~~[^~]*~~')


def is_price_cell(cell):
    return bool(PRICE_CELL_RE.match(norm_num(cell)))


def norm_num(cell):
    """去掉删除线旧价（`~~4.20~~ 2.10`）与加粗，取现价文本"""
    c = STRIKE_RE.sub('', cell or '')
    return c.replace('**', '').replace('`', '').strip()


ID_RE = re.compile(r'^[A-Za-z][A-Za-z0-9._+-]*$')
HAS_DIGIT = re.compile(r'\d')


def pick_model_id(row):
    """从一行里挑出模型 ID：
    1) 首列首个 token（去掉 ** / `）匹配 ID_RE 即采用
    2) 否则扫描其余单元格，取首个「含字母、匹配 ID_RE、且含数字」的 token
       （语音 / 工具表的模型名在中间列，如 `同步语音合成 T2A | speech-2.8-hd | … | 3.50`）
    """
    if row and row[0]:
        tok = re.sub(r'\*\*|`', '', row[0]).split()
        if tok and ID_RE.match(tok[0]):
            return tok[0]
    for cell in row[1:]:
        tok = (cell or '').strip().split()
        if not tok:
            continue
        t = tok[0].strip('`*')
        if ID_RE.match(t) and HAS_DIGIT.search(t):
            return t
    return None


def official_prices(pricing_json):
    """tables.json → {model_id: [[价格单元格...], ...]}（按官方行顺序）"""
    data = json.load(open(pricing_json, encoding='utf-8'))
    out = {}
    for t in data.get('md_tables', []) + data.get('html_tables', []):
        for row in t['rows']:
            if len(row) < 2:
                continue
            mid = pick_model_id(row)
            if not mid:
                continue
            prices = [c.strip() for c in row[1:] if is_price_cell(c)]
            if not prices:
                continue
            out.setdefault(mid, []).append(prices)
    return out


def find_rows(data):
    """{model_id: (section, row_index, row)}"""
    out = {}
    for sec in data['sections']:
        if sec.get('kind') != 'table':
            continue
        for ri, row in enumerate(sec['rows']):
            for t, v in zip(sec['row_types'], row):
                if isinstance(v, dict) and 't' in v:
                    t, v = v['t'], v['v']
                if t == 'model_id':
                    out[v['id'] if isinstance(v, dict) else v] = (sec, ri, row)
                    break
    return out


def cell_text(v):
    if isinstance(v, dict):
        if 'raw' in v:
            return TAG_RE.sub('', v['raw'])
        if 'v' in v:
            return str(v['v'])
    return '' if v is None else str(v)


def expected_text(prices):
    out = []
    for p in prices:
        v = norm_num(p)
        out.append(v if v.startswith('¥') else '¥' + v)
    return ' / '.join(out)


def append_diff(date, lines):
    path = os.path.join(ROOT, 'diff', f'{date}.md')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    head = f'# {date} 模型数据变更\n'
    section = '## MiniMax\n'
    text = open(path, encoding='utf-8').read() if os.path.exists(path) else head
    if section in text:
        text = text.rstrip('\n') + '\n' + '\n'.join(lines) + '\n'
    else:
        text = text.rstrip('\n') + '\n\n' + section + '\n' + '\n'.join(lines) + '\n'
    open(path, 'w', encoding='utf-8').write(text)
    print(f'变更记录已写入 {path}')


def main():
    args = sys.argv[1:]
    pricing = data_path = date = None
    apply = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--pricing':
            pricing = args[i + 1]; i += 2
        elif a == '--data':
            data_path = args[i + 1]; i += 2
        elif a == '--date':
            date = args[i + 1]; i += 2
        elif a == '--apply':
            apply = True; i += 1
        else:
            i += 1
    if not pricing:
        raise SystemExit(__doc__)
    data_path = data_path or DEFAULT_DATA

    prices = official_prices(pricing)
    data = json.load(open(data_path, encoding='utf-8'))
    rows = find_rows(data)

    changes, notes, drift = [], [], []
    for mid, price_rows in prices.items():
        if mid not in rows:
            continue
        sec, ri, row = rows[mid]
        rts = sec['row_types']
        price_idx = next((i for i, t in enumerate(rts) if t == 'price'), None)
        if price_idx is None:
            continue
        cur_cell = row[price_idx]
        cur_text = cell_text(cur_cell)

        if len(price_rows) == 1:
            want = expected_text(price_rows[0])
            if cur_text.strip() != want:
                changes.append((f'价格：{mid} `{cur_text.strip()}` → `{want}`',
                                sec, ri, price_idx, want))
        else:
            haystack = cur_text
            for t, v in zip(rts, row):
                if t == 'mdesc':
                    haystack += ' ' + cell_text(v)
            nums = set(NUM_RE.findall(haystack))
            # 多档规格（视频 2K/768P、M3 的 ≤512k/>512k、语音同步/异步）只校验首行，
            # 其余档位需人工核对说明列
            missing = sorted({norm_num(p).lstrip('¥') for p in price_rows[0]} - nums)
            if missing:
                drift.append(f'{mid}: 官方首行价格 {missing} 未出现在价格列或说明列'
                             f'（共 {len(price_rows)} 档规格，需人工核对）')

    print(f'官方价格模型 {len(prices)} 个 · data 收录 {len(rows)} 个')
    for n in drift:
        print('漂移:', n)
    for c in changes:
        print('变更:', c[0])
    if not changes and not drift:
        print('OK: 官方价格与 data/minimax.json 一致，无需回填')

    if not apply or not changes:
        return 0

    for _, sec, ri, ci, want in changes:
        sec['rows'][ri][ci] = {'raw': f'<span class="mono-dim">{want}</span>'}
    json.dump(data, open(data_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'已回填 {len(changes)} 处 → {data_path}')

    if date:
        append_diff(date, ['- ' + c[0] for c in changes])
    else:
        print('未传 --date，跳过 diff 记录（建议补写 diff/<日期>.md）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
