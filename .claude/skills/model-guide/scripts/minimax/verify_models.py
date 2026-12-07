"""【MiniMax 专用】官方模型清单（faq/models）与 data/minimax.json 的差集校验。

用法:
    python scripts/minimax/verify_models.py _g_minimax/faq_models.md
    python scripts/minimax/verify_models.py _g_minimax/faq_models.tables.json

检查项:
    1. 官方「可用模型」+「历史模型」两区出现的模型 ID 必须全部收录在 data/minimax.json
       （缺失即 exit 1，防止漏收新模型或漏放下线模型）
    2. data 中存在、但官方清单没有的 ID 列为警告（通常是价格页在售但清单页未列的变体，
       如 MiniMax-H3-Highspeed / -Lite / -Max / -Regeneration / -Context-IR）
    3. 仅大小写不同的 ID 单独提示（官方混用 `MiniMax-M4` 与 `speech-2.8-hd` 两种写法）

数据文件默认取 .claude/skills/model-guide/data/minimax.json，可用 --data 覆盖。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from fetch_docs import parse_md_tables   # noqa: E402

DEFAULT_DATA = os.path.join(SKILL_DIR, 'data', 'minimax.json')
LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]*\)')
ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+-]*$')


def clean_id(cell):
    c = cell.strip()
    m = LINK_RE.search(c)
    if m:
        c = m.group(1)
    c = c.strip().strip('`*').strip()
    return c if ID_RE.match(c) else None


def official_ids(src):
    if src.endswith('.json'):
        tables = json.load(open(src, encoding='utf-8')).get('md_tables', [])
    else:
        tables = parse_md_tables(open(src, encoding='utf-8').read())
    ids = []
    for t in tables:
        for row in t['rows']:
            if not row:
                continue
            mid = clean_id(row[0])
            if mid:
                ids.append(mid)
    return list(dict.fromkeys(ids))


def data_ids(data):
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


def main():
    args = sys.argv[1:]
    src = data_path = None
    i = 0
    while i < len(args):
        if args[i] == '--data':
            data_path = args[i + 1]; i += 2
        elif not args[i].startswith('-'):
            src = args[i]; i += 1
        else:
            i += 1
    if not src:
        raise SystemExit(__doc__)
    data_path = data_path or DEFAULT_DATA

    official = official_ids(src)
    if not official:
        print(f'错误: 未能从 {src} 解析出任何官方模型 ID')
        sys.exit(1)

    data = json.load(open(data_path, encoding='utf-8'))
    have = data_ids(data)
    lower = {x.lower(): x for x in have}

    missing, case_only = [], []
    for m in official:
        if m in have:
            continue
        if m.lower() in lower:
            case_only.append((m, lower[m.lower()]))
        else:
            missing.append(m)
    extra = sorted(have - set(official))

    print(f'官方模型 {len(official)} 个 · data 收录 {len(have)} 个')
    for m, got in case_only:
        print(f'注意: 大小写差异 官方 `{m}` vs data `{got}`（以官方为准）')
    if extra:
        print(f'提示: data 中有 {len(extra)} 个官方清单未列出的 ID'
              f'（多为价格页在售变体）: {extra}')

    if missing:
        print('错误: 官方有、data 缺失:', missing)
        print('FAIL: 官方模型清单与 data/minimax.json 不一致')
        sys.exit(1)
    print('OK: 官方模型清单与 data/minimax.json 一致')


if __name__ == '__main__':
    main()
