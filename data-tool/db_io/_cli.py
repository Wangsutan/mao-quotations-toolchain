"""
命令行界面：参数解析、入口函数。
"""

import argparse
import logging
import sys
import os
from typing import Optional

from ._config import DEFAULT_INPUT, DEFAULT_OUTPUT, DEFAULT_DB, DEFAULT_SKIP_COLLECTIONS
from ._db import init_db
from ._importer import import_from_json
from ._exporter import export_to_json

logger = logging.getLogger(__name__)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description="《毛主席语录》数据处理工具")
    parser.add_argument(
        "--mode",
        choices=["import", "export", "both"],
        default="both",
        help="执行模式（默认: both）",
    )
    parser.add_argument(
        "--input",
        default=DEFAULT_INPUT,
        help="输入 JSON 文件路径",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help="输出 JSON 文件路径",
    )
    parser.add_argument(
        "--classic-db",
        default=DEFAULT_DB,
        help="经典语录数据库路径",
    )
    parser.add_argument(
        "--skip-collection",
        action="append",
        help="要跳过的 collection 名称（可多次指定），默认跳过 人民日报刊载",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    args = _parse_args(argv or sys.argv[1:])

    skip_collections = args.skip_collection or DEFAULT_SKIP_COLLECTIONS

    if args.mode in ("import", "both"):
        logger.info("导入模式")
        init_db(args.classic_db)
        import_from_json(args.input, args.classic_db, skip_collections)

    if args.mode in ("export", "both"):
        if args.mode == "export" and not os.path.exists(args.classic_db):
            logger.error("数据库 %s 不存在，无法导出", args.classic_db)
            sys.exit(1)
        logger.info("导出模式")
        export_to_json(args.classic_db, args.output)


if __name__ == "__main__":
    main()
