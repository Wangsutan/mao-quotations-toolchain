# -*- coding: utf-8 -*-

"""
配置与常量：路径、CSV 列名、去重条件。
"""

from pathlib import Path

# ── 路径 ────────────────────────────────────────────────────────────
_PKG_DIR = Path(__file__).resolve().parent
PROJECT_DIR = _PKG_DIR.parent.parent
DEFAULT_CSV = _PKG_DIR / "补遗.csv"
DEFAULT_DB = PROJECT_DIR / "maozedong_quotes.db"

# ── CSV 列名 ────────────────────────────────────────────────────────
COL_DATE = "日期"
COL_LINK = "链接"
COL_HAS_QUOTE = "是否存在《毛主席语录》"
COL_EDITION = "版面"
COL_TITLE = "标题"
COL_CONTENT = "内容"
ALL_COLUMNS = [COL_DATE, COL_LINK, COL_HAS_QUOTE, COL_EDITION, COL_TITLE, COL_CONTENT]

# ── 导入条件 ────────────────────────────────────────────────────────
# 条件1: has_quote 字段必须为 TRUE（大小写不敏感）
HAS_QUOTE_VALUE = "TRUE"

# 条件2a: 标题必须包含此关键词
TITLE_KEYWORD = "毛主席语录"
# 条件2b: 标题包含此模式时跳过（已带标题栏）
TITLE_SKIP_PATTERN = "[毛主席语录]"
