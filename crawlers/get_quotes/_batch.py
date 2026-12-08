# -*- coding: utf-8 -*-

"""
分批并发处理：ThreadPoolExecutor 编排 + 批量写库。
"""

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from ._config import Record, CFG
from ._db import update_content
from ._fetcher import fetch_single_quote

logger = logging.getLogger(__name__)


def process_batch(
    records: list[Record], batch_num: int, total_batches: int
) -> tuple[int, int]:
    """并发处理一批记录并写入数据库"""
    logger.info(
        "📦 批次 %d/%d 开始，共 %d 条",
        batch_num,
        total_batches,
        len(records),
    )

    with ThreadPoolExecutor(max_workers=CFG.max_workers) as executor:
        futures = {executor.submit(fetch_single_quote, r): r for r in records}
        results = [f.result() for f in as_completed(futures)]

    success_count = 0
    fail_count = 0

    for r in results:
        if r.content:
            update_content(r.id, r.content)
            success_count += 1
        else:
            logger.error("❌ 失败: %s | %s - %s", r.date, r.edition, r.error)
            fail_count += 1

    logger.info(
        "📦 批次 %d/%d 完成: 成功 %d, 失败 %d",
        batch_num,
        total_batches,
        success_count,
        fail_count,
    )
    return success_count, fail_count


def run_update(limit: int | None = None) -> None:
    """执行全量 / 限定条数的更新"""
    from ._db import get_records_to_update

    records = get_records_to_update(limit)
    total = len(records)

    if total == 0:
        logger.info("没有需要更新的记录")
        return

    logger.info(f"共找到 {total} 条记录需要更新")

    batches = [records[i : i + CFG.batch_size] for i in range(0, total, CFG.batch_size)]
    total_batches = len(batches)
    logger.info(
        "分为 %d 批，每批 %d 条，并发数 %d",
        total_batches,
        CFG.batch_size,
        CFG.max_workers,
    )

    start_time = time.time()
    total_success = 0
    total_fail = 0

    for i, batch in enumerate(batches, 1):
        success, fail = process_batch(batch, i, total_batches)
        total_success += success
        total_fail += fail

        if i < total_batches:
            time.sleep(CFG.inter_batch_delay)

    elapsed = time.time() - start_time
    speed = total / elapsed if elapsed > 0 else 0

    logger.info(
        "📊 最终统计: 成功 %d / 失败 %d / 总计 %d | 耗时 %.2f 分 | %.2f 条/秒",
        total_success,
        total_fail,
        total,
        elapsed / 60,
        speed,
    )
