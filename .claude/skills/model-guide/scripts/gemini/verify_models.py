#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【Google Gemini 专用】官方抓取文本 vs data/gemini.json 的模型 ID 差集校验。

背景（2026-11-30 复盘）:
    ai.google.dev 经公共代理/WebFetch 可能返回旧快照（曾拿到 Last updated 2026-10-28
    的 models 页），导致 2026-11-10 / 11-12 / 11-18 发布的 gemini-4-carbon /
    hydrogen / neon 全部漏收，而 diff 仍记录“核对一致”。此脚本用于兜底：
    从抓取文本中提取官方模型 ID，与 data JSON 的模型 ID 集合做差集，缺失即失败。

用法:
    python scripts/gemini/verify_models.py _g_gemini/models.txt
    python scripts/gemini/verify_models.py _g_gemini/models.txt _g_gemini/pricing.txt
    python scripts/gemini/verify_models.py models.txt --data .claude/skills/model-guide/data/gemini.json

退出码:
    0 = 官方文本中的模型 ID 均已在 data 中
    1 = 存在缺失模型（官方有、data 无）
    2 = 输入文件为空或未提取到任何 gemini-* 模型 ID
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DATA = os.path.join(SKILL_DIR, 'data', 'gemini.json')

# 只匹配真实模型 ID，排除 gemini-api、gemini-X.Y 等模板/路径片段
MODEL_RE = re.compile(
    r'\bgemini-(?:\d[0-9.]*|embedding|robotics|omni|nano-banana)-[a-z0-9][a-z0-9.\-]*\b'
)
LAST_UPDATED_RE = re.compile(r'Last updated\s+(\d{4}-\d{2}-\d{2})', re.I)
# 文档页锚点（#gemini-4-stable / #gemini-3-models 等），不是模型 ID
ANCHOR_RE = re.compile(r'^gemini-\d+(?:\.\d+)?-(?:stable|models|preview)$')
# 已关停的历史预览快照（如 gemini-2.5-flash-preview-09-2025），通常不收录进主表
RETIRED_PREVIEW_RE = re.compile(r'-preview-\d{2}-\d{4}$')
# 官方页面 URL slug 与 data 中实际 model code 的别名映射
ALIASES = {
    'gemini-omni-flash': 'gemini-omni-1.1-flash',
    'gemini-3.1-pro-preview-customtools': 'gemini-3.1-pro-preview',
}


def official_ids(paths):
    ids, dates, ignored = set(), set(), set()
    for path in paths:
        text = open(path, encoding='utf-8', errors='replace').read()
        dates.update(LAST_UPDATED_RE.findall(text))
        # 去掉 Markdown 标题锚点 {#gemini-...} 与页内链接 #fragment，避免误判为模型 ID
        text = re.sub(r'\{#[^}]*\}', '', text)
        text = re.sub(r'#[a-z0-9][a-z0-9.\-]*', '', text)
        for m in MODEL_RE.finditer(text):
            mid = m.group(0).rstrip('.,)')
            mid = ALIASES.get(mid, mid)
            if mid in ('gemini-2.5', 'gemini-3', 'gemini-4'):
                continue
            if ANCHOR_RE.match(mid):
                continue
            if RETIRED_PREVIEW_RE.search(mid):
                ignored.add(mid)
                continue
            ids.add(mid)
    return ids, dates, ignored


def data_ids(path):
    data = json.load(open(path, encoding='utf-8'))
    ids = set()
    for sec in data.get('sections', []):
        # 只比较主表模型；排除命名规律、能力矩阵、弃用表
        if sec.get('kind') != 'table' or sec.get('id') in ('naming', 'matrix', 'deprecated'):
            continue
        for row in sec.get('rows', []) or []:
            if not row:
                continue
            cell = row[0]
            if isinstance(cell, dict) and cell.get('id'):
                ids.add(cell['id'])
            elif isinstance(cell, str):
                ids.add(cell)
    return ids


def main():
    ap = argparse.ArgumentParser(description='校验 Gemini 官方模型 ID 与 data JSON 是否一致')
    ap.add_argument('texts', nargs='+', help='fetch_docs.py 输出的官方文本（models/pricing 等）')
    ap.add_argument('--data', default=DEFAULT_DATA, help=f'data JSON（默认 {DEFAULT_DATA}）')
    ap.add_argument('--max-extra', type=int, default=20, help='额外模型最多打印条数（默认 20）')
    args = ap.parse_args()

    official, dates, ignored = official_ids(args.texts)
    data = data_ids(args.data)

    if not official:
        print('FAIL: 未从官方文本中提取到任何 gemini-* 模型 ID（输入可能为空或页面结构变化）')
        return 2

    missing = sorted(official - data)
    extra = sorted((data - official) - ignored)

    print(f'官方模型 ID: {len(official)}  data 当前模型 ID（去重）: {len(data)}  data: {args.data}')
    if dates:
        print('官方快照日期: ' + ', '.join(sorted(dates)))
    if ignored:
        print(f'已忽略历史预览快照 {len(ignored)} 个: ' + ', '.join(sorted(ignored)))

    if missing:
        print('\n缺失模型（官方有、data 无）:')
        for mid in missing:
            print(f'  - {mid}')
    if extra:
        print(f'\ndata 额外模型（官方本次文本未列出，通常为历史/辅助模型，共 {len(extra)}）:')
        for mid in extra[:args.max_extra]:
            print(f'  - {mid}')
        if len(extra) > args.max_extra:
            print(f'  ... 其余 {len(extra) - args.max_extra} 个省略')

    if missing:
        print('\nFAIL: 存在缺失模型，请更新 data/gemini.json 后重试')
        return 1
    print('\nOK: 官方模型均已收录')
    return 0


if __name__ == '__main__':
    sys.exit(main())
