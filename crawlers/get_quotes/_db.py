# -*- coding: utf-8 -*-

"""
数据库操作：连接、查询待更新记录、更新内容、统计。
"""

import sqlite3
import threading
from pathlib import Path
from typing import Optional

from ._config import Record

_DB_PATH = Path(__file__).resolve().parent.parent.parent / "maozedong_quotes.db"
_db_lock = threading.Lock()


def _get_db_connection() -> sqlite3.Connection:
    """获取新的数据库连接"""
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def get_records_to_update(limit: Optional[int] = None) -> list[Record]:
    """获取需要更新内容的文章记录（content 仍为占位符 '毛主席语录'）"""
    conn = _get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT id, date, edition, url
        FROM articles
        WHERE content = '毛主席语录'
          AND url LIKE '%cn.govopendata.com%'
          AND url NOT LIKE '%reader.jojokanbao.cn%'
        ORDER BY date
    """
    if limit is not None:
        query += f" LIMIT {limit}"

    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()

    return [Record(row["id"], row["date"], row["edition"], row["url"]) for row in rows]


def count_pending() -> int:
    """统计待更新记录数"""
    conn = _get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) as total
        FROM articles
        WHERE content = '毛主席语录'
          AND url LIKE '%cn.govopendata.com%'
          AND url NOT LIKE '%reader.jojokanbao.cn%'
    """)
    total = cursor.fetchone()["total"]
    conn.close()
    return total


def update_content(record_id: int, content: str) -> None:
    """更新单条记录的内容（线程安全）"""
    with _db_lock:
        conn = _get_db_connection()
        try:
            conn.execute(
                "UPDATE articles SET content=? WHERE id=?", (content, record_id)
            )
            conn.commit()
        finally:
            conn.close()
