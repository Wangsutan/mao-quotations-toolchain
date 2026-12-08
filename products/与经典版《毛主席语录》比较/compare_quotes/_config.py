"""
路径/模型/collection 常量。
"""

from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent
PROJECT_DIR = _PKG_DIR.parent

DEFAULT_DB = str(PROJECT_DIR / "data" / "classic_quotes.db")
DEFAULT_REPORT = str(PROJECT_DIR / "output" / "comparison_report.txt")
DEFAULT_JSON = str(PROJECT_DIR / "output" / "comparison_result.json")
DEFAULT_THRESHOLD = 0.85
DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"

COLLECTION_MAO = "毛主席语录"
COLLECTION_RMRB = "人民日报刊载的《毛主席语录》"
