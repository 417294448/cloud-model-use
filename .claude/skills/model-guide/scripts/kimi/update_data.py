"""【Moonshot Kimi 专用】官方数据 → data/kimi.json 的差异报告与自动回填。

用法:
    python scripts/kimi/update_data.py --pricing _g_kimi/pricing_chat.tables.json \
        --overview _g_kimi/api_models_overview.md                # 只报告
    python scripts/kimi/update_data.py --pricing ... --overview ... --apply --date 2026-12-07

数据来源（均由 scripts/kimi/fetch_docs.py 产出）:
    --pricing   pricing_chat.tables.json   价格表（RSC DocTable 解析结果，md 版是空壳）
    --overview  api_models_overview.md     参数对照表（Context window 行）

检查 / 回填项（只动客观字段，编辑字段一律不碰）:
    1. 价格档位：官方输入价 → 页面 6 档（page-style.md 区间），与 data 的 price 单元格比较
    2. 上下文：官方 Context window → data 中列名为「上下文」「输入」的 ctx 单元格
    3. 覆盖：价格页在售模型必须在 data 中存在（缺失只报告，不自动插行——新模型需人工补说明）

--apply 时写回 data/kimi.json，并在有变更时把变更记录追加到 diff/<date>.md 的
`## Moonshot Kimi` 分节（同一天已有该分节则追加到分节末尾）。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SKILL_DIR)))
sys.path.insert(0, HERE)
from fetch_docs import parse_md_tables   # noqa: E402

DEFAULT_DATA = os.path.join(SKILL_DIR, 'data', 'kimi.json')
CTX_COLUMNS = ('上下文', '输入')          # 只回填这两列；「输出」来自 quickstart，不在此处
PRICE_RE = re.compile(r'\$?\s*([0-9]+(?:\.[0-9]+)?)')


def tier_of(input_price):
    """官方输入价（USD / MTok）→ 页面价格档位 key（区间见 references/page-style.md）"""
    if input_price >= 100:
        return 'sky'
    if input_price >= 10:
        return 'expensive'
    if input_price >= 2:
        return 'high'
    if input_price >= 0.5:
        return 'mid'
    if input_price >= 0.1:
        return 'low'
    return 'cheap'


def parse_price(cell):
    m = PRICE_RE.search(cell or '')
    return float(m.group(1)) if m else None


def official_prices(pricing_json):
    """tables.json → {model_id: {'input': float, 'output': float, 'cached': float, 'columns': [...]}}"""
    out = {}
    data = json.load(open(pricing_json, encoding='utf-8'))
    for t in data.get('doc_tables', []):
        cols = t['columns']
        for row in t['rows']:
            if not row:
                continue
            mid = row[0].strip().strip('`')
            if not mid:
                continue
            entry = {'columns': cols, 'raw': row}
            for name, cell in zip(cols, row):
                key = name.strip().lower()
                if key == 'model':
                    continue
                v = parse_price(cell)
                if v is None:
                    continue
                if key == 'input':
                    entry['input'] = v
                elif key == 'output':
                    entry['output'] = v
                elif key.startswith('cached'):
                    entry['cached'] = v
            out[mid] = entry
    return out


def official_context(overview_md):
    """参数对照表 → {model_id: '1M' / '256K' ...}

    表头形如 `| Parameter | K3 series | `kimi-k2.7-code` | `kimi-k2.6` |`；
    「xxx series」列按 id 前缀匹配（K3 series → kimi-k3*）。
    """
    md = open(overview_md, encoding='utf-8').read()
    out = {}
    for t in parse_md_tables(md):
        header = t['columns']
        for row in t['rows']:
            if not row or row[0].strip().lower() != 'context window':
                continue
            for name, cell in zip(header[1:], row[1:]):
                value = re.sub(r'\s*tokens?\s*', '', cell.strip(), flags=re.I).strip()
                if not value:
                    continue
                col = name.strip().strip('`')
                m = re.match(r'^(\S+)\s+series$', col, re.I)
                if m:
                    out[('prefix', 'kimi-' + m.group(1).lower())] = value
                else:
                    out[('id', col)] = value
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


def ctx_value(cell):
    if isinstance(cell, dict):
        return cell.get('v')
    if isinstance(cell, dict) and 't' in cell:
        return None
    return cell


def append_diff(date, lines):
    path = os.path.join(ROOT, 'diff', f'{date}.md')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    head = f'# {date} 模型数据变更\n'
    section = '## Moonshot Kimi\n'
    if os.path.exists(path):
        text = open(path, encoding='utf-8').read()
    else:
        text = head
    if section in text:
        text = text.rstrip('\n') + '\n' + '\n'.join(lines) + '\n'
    else:
        text = text.rstrip('\n') + '\n\n' + section + '\n' + '\n'.join(lines) + '\n'
    open(path, 'w', encoding='utf-8').write(text)
    print(f'变更记录已写入 {path}')


def main():
    args = sys.argv[1:]
    pricing = overview = data_path = None
    apply = False
    date = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--pricing':
            pricing = args[i + 1]; i += 2
        elif a == '--overview':
            overview = args[i + 1]; i += 2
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
    contexts = official_context(overview) if overview else {}
    data = json.load(open(data_path, encoding='utf-8'))
    rows = find_rows(data)

    changes, notes, missing = [], [], []
    for mid, p in prices.items():
        if mid not in rows:
            missing.append(mid)
            continue
        sec, ri, row = rows[mid]
        rts = sec['row_types']
        detail = ' / '.join(
            f'{c} {v}' for c, v in zip(p['columns'], p['raw']) if c.strip().lower() != 'model')

        # 1) 价格档位
        if 'input' in p:
            want = tier_of(p['input'])
            for ci, (t, v) in enumerate(zip(rts, row)):
                if isinstance(v, dict) and 't' in v:
                    t, v = v['t'], v['v']
                if t != 'price':
                    continue
                if not isinstance(v, str):
                    notes.append(f'{mid}: 价格单元格非档位 key（{v!r}），需人工处理')
                elif v != want:
                    changes.append((f'价格档位：{mid} {v} → {want}（官方 {detail}）', sec, ri, ci, want))
                break

        # 2) 上下文
        ctx = contexts.get(('id', mid))
        if ctx is None:
            for (kind, key), val in contexts.items():
                if kind == 'prefix' and mid.startswith(key):
                    ctx = val
                    break
        if ctx:
            for ci, (t, v) in enumerate(zip(rts, row)):
                if t != 'ctx' or sec['columns'][ci] not in CTX_COLUMNS:
                    continue
                cur = ctx_value(v)
                if cur != ctx:
                    changes.append((f'上下文：{mid} {sec["columns"][ci]} {cur} → {ctx}', sec, ri, ci, ctx))

    # 报告
    print(f'价格页在售 {len(prices)} 个 · data 收录 {len(rows)} 个 · 官方上下文条目 {len(contexts)} 个')
    for mid in missing:
        print(f'!! 官方在售但 data 未收录（需人工新增行并补说明）: {mid}')
    for n in notes:
        print('注意:', n)
    for c in changes:
        print('变更:', c[0])
    if not changes and not missing:
        print('OK: 官方价格档位与上下文同 data/kimi.json 一致，无需回填')

    if not apply or not changes:
        return 1 if missing else 0

    # 回填（只改 price 档位 key 与 ctx 值，结构与编辑字段不动）
    for _, sec, ri, ci, new in changes:
        row = sec['rows'][ri]
        cur = row[ci]
        if isinstance(cur, dict) and 't' not in cur and 'v' in cur:
            cur['v'] = new
        else:
            row[ci] = new
    json.dump(data, open(data_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'已回填 {len(changes)} 处 → {data_path}')

    if date:
        append_diff(date, ['- ' + c[0] for c in changes])
    else:
        print('未传 --date，跳过 diff 记录（建议补写 diff/<日期>.md）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
