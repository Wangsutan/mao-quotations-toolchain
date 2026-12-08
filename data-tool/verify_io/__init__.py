"""
verify_io — 验证导入/导出操作的数据完整性。

用法：
    python -m verify_io
    python -m verify_io -c "毛主席语录"
"""

from ._cli import main

__all__ = ["main"]
