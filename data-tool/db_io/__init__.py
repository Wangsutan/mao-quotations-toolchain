"""
语录数据工具 — classic_quotes.db 的导入/导出工具。

用法：
    python -m db_io
    python -m db_io --mode import
    python -m db_io --mode export

产出的数据供「毛主席语录扩展版」项目中的语义比对工具使用。
"""

from ._cli import main

__all__ = ["main"]
