# -*- coding: utf-8 -*-

"""
补遗 — 遗漏数据补充工具。

用法：
    python -m reconciliation.补遗
    python -m reconciliation.补遗 --csv /path/to/file.csv --dry-run

Python API：
    from 补遗 import run_import
    run_import("补遗.csv", "maozedong_quotes.db")
    run_import(dry_run=True)
"""

from ._cli import main
from ._importer import run_import

__all__ = ["main", "run_import"]
