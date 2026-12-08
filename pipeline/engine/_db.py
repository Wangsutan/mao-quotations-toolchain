"""
数据库工具模块：数据库连接与查询。
"""

import logging
import os
import sqlite3
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)


def connect_db(db_path: str) -> Optional[sqlite3.Connection]:
    """
    连接 SQLite 数据库。

    Parameters
    ----------
    db_path : 数据库文件路径。

    Returns
    -------
    数据库连接对象，失败时返回 ``None``。
    """
    logger.info("📂 连接数据库: %s", db_path)
    if not os.path.exists(db_path):
        logger.error("❌ 数据库文件不存在: %s", db_path)
        return None
    try:
        conn = sqlite3.connect(db_path)
        logger.info("✅ 数据库连接成功")
        return conn
    except sqlite3.Error as e:
        logger.error("❌ 数据库连接失败: %s", e)
        return None


def query_quotes(conn: sqlite3.Connection) -> Optional[pd.DataFrame]:
    """
    查询 ``articles`` 表中标题为 '毛主席语录' 的所有记录。

    Parameters
    ----------
    conn : 数据库连接。

    Returns
    -------
    包含 ``content``、``date``、``title``、``url`` 列的 DataFrame。
    """
    query = """
        SELECT content, date, title, url
        FROM articles
        WHERE title = '毛主席语录'
          AND content IS NOT NULL
          AND content != ''
    """
    try:
        df = pd.read_sql_query(query, conn)
        logger.info("✅ 查询成功，共获取 %d 条原始记录", len(df))
        if len(df) > 0:
            logger.info("   日期范围: %s 至 %s", df["date"].min(), df["date"].max())
        return df
    except Exception as e:
        logger.error("❌ 查询失败: %s", e)
        return None
