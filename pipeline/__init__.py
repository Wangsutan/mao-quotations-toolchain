#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
pipeline — 毛主席语录数据处理管线。

用法：
    python -m pipeline [db_path]

API：
    from pipeline import main
    main("../maozedong_quotes.db")
"""

from .engine._cli import main

__all__ = ["main"]
