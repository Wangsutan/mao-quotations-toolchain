# -*- coding: utf-8 -*-

"""
命令行界面：参数解析、打印输出。
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from ._db import count_pending
from ._batch import run_update
from ._test import run_test

_LOG_FILE = Path(__file__).resolve().parent.parent.parent / "get_quotes.log"
_DB_PATH = Path(__file__).resolve().parent.parent.parent / "maozedong_quotes.db"

# ── 日志（模块级，只在 cli 模块被加载时初始化一次） ──────────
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
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="爬取人民日报电子版毛主席语录真实内容（并行版本）",
    )
    parser.add_argument(
        "--test",
        nargs="?",
        const=True,
        default=False,
        metavar="URL",
        help="测试单个URL（可选项：指定URL）",
    )
    parser.add_argument(
        "--count",
        action="store_true",
        help="统计需要更新的记录数",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        metavar="N",
        help="限制处理的记录数",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口"""
    logger.info("=" * 80)
    logger.info(f"程序启动: {datetime.now()}")
    logger.info(f"数据库路径: {_DB_PATH}")

    args = _parse_args(argv or sys.argv[1:])

    if args.test is not False:
        url: Optional[str] = args.test if isinstance(args.test, str) else None
        run_test(url)
    elif args.count:
        total = count_pending()
        print(f"需要更新的记录数: {total}")
    else:
        run_update(limit=args.limit)

    logger.info(f"程序结束: {datetime.now()}")


if __name__ == "__main__":
    main()
