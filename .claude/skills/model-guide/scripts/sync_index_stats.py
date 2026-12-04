# -*- coding: utf-8 -*-
"""兼容入口：index.html 统计数字核对 / 同步（实际逻辑已并入 render_index.py）。

背景：旧版 index.html 是手写 iframe 外壳，hero 统计（Models / Vendors / Max context）
靠本脚本正则回写。新版 index.html 由 render_index.py 从 site.json + data JSON 整体生成，
统计数字在渲染时汇总注入（口径不变：Vendors = site.json 注册厂商数；
Models = Σ 各厂商「收录模型」向下取整到 10 显示 'N+'；Max context = 数值最大者原始串）。
保留本脚本只为兼容既有命令与文档习惯。

用法（任意目录执行）：
    python .claude/skills/model-guide/scripts/sync_index_stats.py            # 只读核对，有差异退出 1
    python .claude/skills/model-guide/scripts/sync_index_stats.py --write    # 重新渲染 index.html 与数据包
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_index  # noqa: E402


if __name__ == '__main__':
    sys.exit(render_index.main([] if '--write' in sys.argv else ['--check']))
