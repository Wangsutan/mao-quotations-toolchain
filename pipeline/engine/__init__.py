#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
pipeline engine — 数据处理核心模块。

内部包，不直接对外暴露。外部通过 ``pipeline`` 包入口调用。
"""

from ._cli import main

__all__ = ["main"]
