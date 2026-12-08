"""
compare_quotes — 经典版《毛主席语录》vs 人民日报刊载版 语义比对。

用法：
    python -m compare_quotes
    python -m compare_quotes --threshold 0.9
"""

from ._cli import main

__all__ = ["main"]
