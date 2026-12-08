#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
爬取人民日报电子版语录真实内容 — 并行版本。

用法:
    python -m crawlers.get_quotes                        # 全量更新
    python -m crawlers.get_quotes --limit N              # 仅处理 N 条
    python -m crawlers.get_quotes --count                # 统计待更新数
    python -m crawlers.get_quotes --test [url]           # 测试单条提取
"""

from ._cli import main

__all__ = ["main"]
