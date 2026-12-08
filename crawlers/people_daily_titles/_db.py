# -*- coding: utf-8 -*-

"""
独立数据库持久化：把标题存入单独的 SQLite 数据库。

与 ``maozedong_quotes.db`` 完全分离，默认文件为项目根的
``people_daily_titles.db``（可用 CLI ``--db`` 覆盖）。
"""

import logging
import sqlite3
from pathlib import Path
from typing import Iterable, NamedTuple, Optional

from ._config import ArticleTitle

logger = logging.getLogger(__name__)

# ── DDL ──────────────────────────────────────────────────────────────
_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS day_titles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    date        TEXT    NOT NULL,
    edition     TEXT    NOT NULL,
    edition_url TEXT    NOT NULL,
    title       TEXT    NOT NULL,
    url         TEXT    NOT NULL UNIQUE,
    anchor      TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

_INSERT_OR_IGNORE_SQL = """
INSERT OR IGNORE INTO day_titles (date, edition, edition_url, title, url, anchor)
VALUES (?, ?, ?, ?, ?, ?)
"""


class SaveStats(NamedTuple):
    """一次批量保存的结果统计。"""

    inserted: int  # 新增条数
    skipped: int  # 已存在而跳过的条数


def init_db(db_path: Path) -> None:
    """初始化独立数据库（幂等）。"""
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(_CREATE_TABLE_SQL)
        conn.commit()
        logger.info("标题数据库初始化完成: %s", db_path)
    except sqlite3.Error as e:
        logger.error("标题数据库初始化失败: %s", e)
        raise
    finally:
        conn.close()


def save_titles(titles: Iterable[ArticleTitle], db_path: Path) -> SaveStats:
    """
    把标题批量写入独立数据库。

    以 ``url`` 唯一去重：重复执行不会产生重复行。
    """
    conn = sqlite3.connect(str(db_path))
    inserted = 0
    skipped = 0
    try:
        for t in titles:
            cursor = conn.execute(
                _INSERT_OR_IGNORE_SQL,
                (t.date, t.edition, t.edition_url, t.title, t.url, t.anchor),
            )
            if cursor.rowcount > 0:
                inserted += 1
            else:
                skipped += 1
        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
        logger.error("标题写入失败: %s", e)
        raise
    finally:
        conn.close()

    logger.info(
        "标题入库完成: 新增 %d 条, 跳过 %d 条 -> %s",
        inserted,
        skipped,
        db_path,
    )
    return SaveStats(inserted=inserted, skipped=skipped)


def count_titles(db_path: Path) -> int:
    """统计独立数据库中的标题总数。"""
    conn = sqlite3.connect(str(db_path))
    try:
        cursor = conn.execute("SELECT COUNT(*) FROM day_titles")
        return int(cursor.fetchone()[0])
    finally:
        conn.close()


def fetch_titles(
    db_path: Path, start: Optional[str] = None, end: Optional[str] = None
) -> list[ArticleTitle]:
    """
    读取标题库中的文章记录，可按日期区间过滤。

    Parameters
    ----------
    db_path : 标题库路径。
    start   : 起始日期 YYYY-MM-DD（含），None 表示不限。
    end     : 截止日期 YYYY-MM-DD（含），None 表示不限。
    """
    sql = "SELECT date, edition, edition_url, title, url, anchor FROM day_titles"
    params: list[str] = []
    if start is not None and end is not None:
        sql += " WHERE date BETWEEN ? AND ?"
        params = [start, end]
    sql += " ORDER BY date, edition, url"

    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    return [
        ArticleTitle(
            date=r[0], edition=r[1], edition_url=r[2], title=r[3], url=r[4], anchor=r[5]
        )
        for r in rows
    ]
