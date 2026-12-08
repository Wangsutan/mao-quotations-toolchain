# -*- coding: utf-8 -*-

"""
导入编排：读取 CSV → 过滤 → 去重 → 入库 → 统计。
"""

import logging
from pathlib import Path

from ._config import DEFAULT_CSV, DEFAULT_DB
from ._reader import read_rows, preview_csv
from ._db import Database

logger = logging.getLogger(__name__)


def run_import(
    csv_path: str = str(DEFAULT_CSV),
    db_path: str = str(DEFAULT_DB),
    dry_run: bool = False,
) -> bool:
    """
    执行补遗导入流程。

    Parameters
    ----------
    csv_path : CSV 文件路径。
    db_path  : SQLite 数据库路径。
    dry_run  : 为 ``True`` 时仅预览，不写入数据库。

    Returns
    -------
    流程正常完成返回 ``True``。
    """
    csv_file = Path(csv_path)
    db_file = Path(db_path)

    if not csv_file.exists():
        logger.error("❌ CSV不存在: %s", csv_path)
        return False

    if not db_file.exists():
        logger.error("❌ 数据库不存在: %s", db_path)
        return False

    db = Database(db_path)
    if not db.table_exists():
        logger.error("❌ articles 表不存在")
        return False

    # ── 预览 ──
    preview_csv(csv_path)

    if dry_run:
        print("\n⚠️  预览模式，不会实际导入")
        return True

    # ── 读取与过滤 ──
    print("\n🚀 开始导入...")
    print("=" * 80)

    rows = read_rows(csv_path)

    # ── 逐条去重 + 入库 ──
    total = len(rows)
    inserted = 0
    skipped_exists = 0
    errors = 0

    for row in rows:
        if db.exists(row):
            logger.info(
                "⏭️  已存在: %s | %s | %s...", row.date, row.edition, row.title[:20]
            )
            skipped_exists += 1
            continue

        try:
            db.insert(row)
            logger.info("✅ 新增: %s | %s | %s", row.date, row.edition, row.title)
            inserted += 1
        except Exception:
            errors += 1

    # ── 统计 ──
    print()
    print("📊 统计:")
    print(f"  有效行数: {total}")
    print(f"  新增: {inserted}")
    print(f"  跳过 (已存在): {skipped_exists}")
    print(f"  错误: {errors}")

    return True
