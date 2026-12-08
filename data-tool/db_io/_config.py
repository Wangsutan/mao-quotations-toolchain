"""
路径/collection 常量。
"""

from pathlib import Path

# ── 文件路径 ──────────────────────────────────────
_PKG_DIR = Path(__file__).resolve().parent
PROJECT_DIR = _PKG_DIR.parent  # 语录数据工具根目录

DEFAULT_INPUT = str(
    PROJECT_DIR / "input" / "language_sentences_backup_20260626_1329.json"
)
DEFAULT_OUTPUT = str(PROJECT_DIR / "output" / "exported_quotes.json")
DEFAULT_DB = str(PROJECT_DIR / "data" / "classic_quotes.db")

# ── Collection 名称 ───────────────────────────────
# 数据库中的两个 collection，分别对应经典版和人民日报版
COLLECTION_MAO = "毛主席语录"
COLLECTION_RMRB = "人民日报刊载的《毛主席语录》"
DEFAULT_SKIP_COLLECTIONS = ["人民日报刊载"]
