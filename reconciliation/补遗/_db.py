# -*- coding: utf-8 -*-

"""
数据库操作：连接检查、存在性判断、插入。
"""

import logging
import sqlite3

from ._reader import CsvRow

logger = logging.getLogger(__name__)


class Database:
    """补遗目标数据库封装。"""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        """建立连接。"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def table_exists(self) -> bool:
        """检查 articles 表是否存在。"""
        conn = self.connect()
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='articles'"
            )
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def exists(self, row: CsvRow) -> bool:
        """
        用 (date, edition, content前100字) 判断是否已存在。
        """
        conn = self.connect()
        try:
            cursor = conn.execute(
                "SELECT id FROM articles WHERE date=? AND edition=? AND substr(content, 1, 100)=?",
                (row.date, row.edition, row.content[:100]),
            )
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def insert(self, row: CsvRow) -> None:
        """插入一条记录。"""
        conn = self.connect()
        try:
            conn.execute(
                """
                INSERT INTO articles (date, edition, title, content, url, matched_keyword)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (row.date, row.edition, row.title, row.content, row.url, "毛主席语录"),
            )
            conn.commit()
        except sqlite3.Error as e:
            logger.error(
                "❌ 错误: %s | %s | %s - %s", row.date, row.edition, row.title, e
            )
            raise
        finally:
            conn.close()
