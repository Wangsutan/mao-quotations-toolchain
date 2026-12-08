"""
日志模块
"""

import logging
import sys
from datetime import datetime
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"  # pipeline/logs/
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = str(
    LOG_DIR / f"quote_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
)


def setup_logger():
    """配置并返回日志记录器"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger(__name__)
