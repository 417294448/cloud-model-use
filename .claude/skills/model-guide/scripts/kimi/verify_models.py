"""【Moonshot Kimi 专用】官方模型 ID 与 data/kimi.json 的差集校验。

用法:
    python scripts/kimi/verify_models.py _g_kimi/models.md
    python scripts/kimi/verify_models.py _g_kimi/models.md --pricing _g_kimi/pricing_chat.tables.json
    python scripts/kimi/verify_models.py _g_kimi/models.html          # 也接受 HTML（走 RSC/md 双通道）

检查项:
    1. 官方模型清单（models 页「Multi-modal Model」+「Deprecated Models」）中出现的模型 ID
       必须全部收录在 data/kimi.json（缺失即 exit 1，防止漏收新模型）
    2. data/kimi.json 中存在、但官方清单没有的 ID 列为警告（通常是历史保留）
    3. 传入 --pricing 时：价格页在售模型（DocTable 行）必须全部收录，且在 data 中有价格档位

数据文件默认取 .claude/skills/model-guide/data/kimi.json，可用 --data 覆盖。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from fetch_docs import parse_doc_table, parse_md_tables   # noqa: E402

DEFAULT_DATA = os.path.join(SKILL_DIR, 'data', 'kimi.json')
ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def clean_id(cell):
    c = cell.strip().strip('`').strip()
    return c if ID_RE.match(c) else None


def official_ids_from_md(md):
    """models 页 md 的两张管道表：首列即模型 ID"""
    ids = []
    for t in parse_md_tables(md):
        for row in t['rows']:
            if not row:
                continue
            mid = clean_id(row[0])
            if mid:
                ids.append(mid)
    return ids


def official_ids_from_html(html):
    ids = []
    for t in parse_doc_table(html):
        for row in t['rows']:
            if row:
                mid = clean_id(row[0])
                if mid:
                    ids.append(mid)
    # models 页表格是普通 HTML <table>，RSC 里没有 DocTable 时回退到 md 管道表
    if not ids:
        for t in parse_md_tables(html):
            for row in t['rows']:
                if row:
                    mid = clean_id(row[0])
                    if mid:
                        ids.append(mid)
    return ids


def data_ids(data):
    """data JSON 全部 table 型 section 的模型 ID（含 historical/deprecated）"""
    ids = set()
    for sec in data['sections']:
        if sec.get('kind') != 'table':
            continue
        for row in sec['rows']:
            for t, v in zip(sec['row_types'], row):
                if isinstance(v, dict) and 't' in v:
                    t, v = v['t'], v['v']
                if t == 'model_id':
                    ids.add(v['id'] if isinstance(v, dict) else v)
    return ids


def priced_ids(data):
    """有价格档位（非 null / 非 raw）的模型 ID"""
    out = set()
    for sec in data['sections']:
        if sec.get('kind') != 'table':
            continue
        for row in sec['rows']:
            for t, v in zip(sec['row_types'], row):
                if isinstance(v, dict) and 't' in v:
                    t, v = v['t'], v['v']
                if t == 'model_id':
                    mid = v['id'] if isinstance(v, dict) else v
                elif t == 'price' and isinstance(v, str):
                    out.add(mid)
    return out


def main():
    args = sys.argv[1:]
    src = pricing = data_path = None
    i = 0
    while i < len(args):
        if args[i] == '--pricing':
            pricing = args[i + 1]
            i += 2
        elif args[i] == '--data':
            data_path = args[i + 1]
            i += 2
        elif not args[i].startswith('-'):
            src = args[i]
            i += 1
        else:
            i += 1
    if not src:
        raise SystemExit(__doc__)
    data_path = data_path or DEFAULT_DATA

    text = open(src, encoding='utf-8').read()
    official = official_ids_from_html(text) if src.endswith('.html') else official_ids_from_md(text)
    if not official:
        print(f'错误: 未能从 {src} 解析出任何官方模型 ID（md 表格可能被剥空，请改传 HTML 或重新抓取）')
        sys.exit(1)
    official = list(dict.fromkeys(official))

    data = json.load(open(data_path, encoding='utf-8'))
    have = data_ids(data)
    missing = [m for m in official if m not in have]
    extra = sorted(have - set(official))

    print(f'官方模型 {len(official)} 个 · data 收录 {len(have)} 个')
    if extra:
        print(f'警告: data 中有 {len(extra)} 个官方清单未列出的 ID（历史保留）: {extra}')

    errors = []
    if missing:
        errors.append(f'官方有、data 缺失: {missing}')

    if pricing:
        pt = json.load(open(pricing, encoding='utf-8'))
        on_sale = []
        for t in pt.get('doc_tables', []):
            for row in t['rows']:
                if row:
                    mid = clean_id(row[0])
                    if mid:
                        on_sale.append(mid)
        on_sale = list(dict.fromkeys(on_sale))
        priced = priced_ids(data)
        print(f'价格页在售 {len(on_sale)} 个: {on_sale}')
        gone = [m for m in on_sale if m not in have]
        if gone:
            errors.append(f'价格页在售但 data 未收录: {gone}')
        noprice = [m for m in on_sale if m in have and m not in priced]
        if noprice:
            errors.append(f'价格页在售但 data 无价格档位: {noprice}')

    for e in errors:
        print('错误:', e)
    if errors:
        print('FAIL: 官方模型与 data/kimi.json 不一致')
        sys.exit(1)
    print('OK: 官方模型清单与 data/kimi.json 一致')


if __name__ == '__main__':
    main()
