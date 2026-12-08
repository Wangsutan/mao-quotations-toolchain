"""
路径/collection 常量。
"""

from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent
PROJECT_DIR = _PKG_DIR.parent  # 语录数据工具根目录

DEFAULT_ORIG = str(
    PROJECT_DIR / "input" / "language_sentences_backup_20260626_1329.json"
)
DEFAULT_EXP = str(PROJECT_DIR / "output" / "exported_quotes.json")
DEFAULT_COMPARE_FIELDS = (
    "text,source,createdAt,language,isStarred,authors,collections,categories,tags"
)
