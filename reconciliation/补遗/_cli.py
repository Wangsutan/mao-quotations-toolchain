# -*- coding: utf-8 -*-

"""
命令行界面：参数解析、入口函数。
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from ._config import DEFAULT_CSV, DEFAULT_DB
from ._importer import run_import

_LOG_FILE = Path(__file__).resolve().parent.parent.parent / "get_quotes.log"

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
    parser = argparse.ArgumentParser(description="导入补遗CSV数据到数据库")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="CSV 文件路径")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite 数据库路径")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际导入")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    logger.info("=" * 80)
    logger.info("🚀 补遗导入工具")
    logger.info(f"CSV: {DEFAULT_CSV}")
    logger.info(f"DB: {DEFAULT_DB}")

    args = _parse_args(argv or sys.argv[1:])
    run_import(args.csv, args.db, args.dry_run)


if __name__ == "__main__":
    main()
