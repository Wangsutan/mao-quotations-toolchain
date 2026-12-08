# -*- coding: utf-8 -*-

"""
数据库操作：初始化表结构、去重检查、保存文章。
"""

import logging
import sqlite3
from typing import Optional

from ._config import CFG

logger = logging.getLogger(__name__)

# ── DDL ──────────────────────────────────────────────────────────────
_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS articles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    date            TEXT    NOT NULL,
    edition         TEXT,
    title           TEXT,
    content         TEXT,
    url             TEXT    UNIQUE,
    matched_keyword TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

_INSERT_SQL = """
INSERT INTO articles (date, edition, title, content, url, matched_keyword)
VALUES (?, ?, ?, ?, ?, ?)
"""

_CHECK_EXISTS_SQL = "SELECT 1 FROM articles WHERE url = ?"


def init_db() -> None:
    """初始化数据库：创建 articles 表（幂等）。"""
    conn = sqlite3.connect(str(CFG.db_path))
    try:
        conn.execute(_CREATE_TABLE_SQL)
        conn.commit()
        logger.info("数据库初始化完成: %s", CFG.db_path)
    except sqlite3.Error as e:
        logger.error("数据库初始化失败: %s", e)
        raise
    finally:
        conn.close()


def article_exists(url: str) -> bool:
    """检查指定 URL 的文章是否已存在。"""
    conn = sqlite3.connect(str(CFG.db_path))
    try:
        cursor = conn.execute(_CHECK_EXISTS_SQL, (url,))
        return cursor.fetchone() is not None
    finally:
        conn.close()


def save_article(
    date: str,
    edition: Optional[str],
    title: Optional[str],
    content: Optional[str],
    url: str,
    keyword: str,
) -> None:
    """
    保存文章到数据库。

    如果 URL 已存在则静默跳过（幂等插入）。
    """
    if article_exists(url):
        logger.debug("跳过已存在的文章: %s", url)
        return

    conn = sqlite3.connect(str(CFG.db_path))
    try:
        conn.execute(_INSERT_SQL, (date, edition, title, content, url, keyword))
        conn.commit()
        logger.debug("已保存: %s | %s | %s", date, edition, title)
    except sqlite3.IntegrityError:
        # 并发下的边界情况：其他进程已写入
        conn.rollback()
        logger.debug("并发跳过（唯一约束冲突）: %s", url)
    finally:
        conn.close()
