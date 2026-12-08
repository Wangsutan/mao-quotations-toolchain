#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
命令行界面：参数解析、流水线编排、日志初始化。
"""

import argparse
import sys
from typing import Optional

from ._config import load_config
from ._db import connect_db, query_quotes
from ._logger import setup_logger
from ._processor import process_data
from ._analyzer import (
    analyze_raw_data,
    calculate_stats,
    print_summary,
    print_top_results,
)
from ._exporter import save_results

logger = setup_logger()

_DEFAULT_DB = "../maozedong_quotes.db"


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="毛主席语录数据分析管线 V10.5",
    )
    parser.add_argument(
        "db_path",
        nargs="?",
        default=_DEFAULT_DB,
        help="SQLite 数据库路径（默认: %(default)s）",
    )
    return parser.parse_args(argv)


def run_pipeline(db_path: str) -> None:
    """
    执行完整的数据分析流水线。

    Parameters
    ----------
    db_path : SQLite 数据库文件的路径。
    """
    logger.info("=" * 70)
    logger.info("🚀 毛主席语录数据分析 V10.5")
    logger.info(f"  数据库路径: {db_path}")
    logger.info("=" * 70)

    # 加载配置
    config = load_config()

    # 连接数据库
    conn = connect_db(db_path)
    if conn is None:
        logger.error("❌ 程序终止：数据库连接失败")
        return

    # 查询数据
    df = query_quotes(conn)
    conn.close()
    if df is None or df.empty:
        logger.error("❌ 程序终止：未查询到数据")
        return

    # 分析原始数据
    analyze_raw_data(df)

    # 处理数据（清洗/合并/拆分）
    (
        df_processed,
        df_multi,
        df_split,
        df_merged,
        _merge_log,
        _split_log,
        _title_removed_log,
    ) = process_data(df, config)

    # 统计和分析
    stats = calculate_stats(df_processed, "全部语录")
    print_top_results(stats)
    print_summary(stats)

    # 保存结果
    save_results(df_processed, df_multi, df_split, df_merged)

    logger.info("=" * 70)
    logger.info("✅ 分析完成！")
    logger.info("=" * 70)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    args = _parse_args(argv or sys.argv[1:])
    run_pipeline(args.db_path)


if __name__ == "__main__":
    main()
