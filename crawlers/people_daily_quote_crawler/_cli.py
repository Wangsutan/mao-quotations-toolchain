# -*- coding: utf-8 -*-

"""
命令行界面:参数解析、日志初始化、入口函数。
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from ._config import CFG
from ._crawler import run_crawler

_LOG_FILE = Path(__file__).resolve().parent.parent.parent / "get_quotes.log"
_DB_PATH = CFG.db_path

# ── 日志初始化(模块加载时执行一次) ────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description='爬取《人民日报》电子版中标题含"毛主席语录"的文章',
    )
    parser.add_argument(
        "--start",
        default=CFG.start_date,
        metavar="YYYY-MM-DD",
        help="起始日期(默认: %(default)s)",
    )
    parser.add_argument(
        "--end",
        default=CFG.end_date,
        metavar="YYYY-MM-DD",
        help="截止日期(默认: %(default)s)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=CFG.request_interval,
        help="请求间隔秒数(默认: %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    logger.info("=" * 80)
    logger.info("程序启动: %s", datetime.now())
    logger.info("数据库路径: %s", _DB_PATH)

    args = _parse_args(argv or sys.argv[1:])

    logger.info(
        "爬取区间: %s 至 %s (间隔 %.1fs)",
        args.start,
        args.end,
        args.interval,
    )

    run_crawler(args.start, args.end)

    logger.info("程序结束: %s", datetime.now())


if __name__ == "__main__":
    main()
