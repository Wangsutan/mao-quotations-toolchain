"""
数据库初始化：创建 ``classic_quotes.db`` 及所有表（幂等）。

``classic_quotes.db`` 包含 4 张表：

  quotes        语录主表
  translations  多语言翻译子表（外键关联 quotes.id）
  vocabulary    生词子表（外键关联 quotes.id）
  notes         学习笔记子表（外键关联 quotes.id）

表结构与 APP 的 JSON 导出格式一致，确保导入时字段一一对应。
"""

import logging
import sqlite3

from ._config import DEFAULT_DB

logger = logging.getLogger(__name__)

# ── DDL ───────────────────────────────────────────

_QUOTES_DDL = """
CREATE TABLE IF NOT EXISTS quotes (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    source TEXT,
    created_at TEXT,
    tags TEXT,
    language TEXT,
    is_starred INTEGER DEFAULT 0,
    authors TEXT,
    collection TEXT,
    categories TEXT
)
"""

_TRANSLATIONS_DDL = """
CREATE TABLE IF NOT EXISTS translations (
    id TEXT PRIMARY KEY,
    quote_id TEXT NOT NULL,
    text TEXT NOT NULL,
    language TEXT NOT NULL,
    is_default INTEGER DEFAULT 0,
    created_at TEXT,
    updated_at TEXT,
    FOREIGN KEY (quote_id) REFERENCES quotes(id)
)
"""

_VOCABULARY_DDL = """
CREATE TABLE IF NOT EXISTS vocabulary (
    id TEXT PRIMARY KEY,
    word TEXT NOT NULL,
    quote_id TEXT NOT NULL,
    created_at TEXT,
    is_starred INTEGER DEFAULT 0,
    FOREIGN KEY (quote_id) REFERENCES quotes(id)
)
"""

_NOTES_DDL = """
CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    quote_id TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT,
    updated_at TEXT,
    FOREIGN KEY (quote_id) REFERENCES quotes(id)
)
"""


def init_db(db_path: str = DEFAULT_DB) -> None:
    """创建 ``classic_quotes.db`` 及所有表（幂等）。"""
    conn = sqlite3.connect(db_path)
    try:
        for ddl in [_QUOTES_DDL, _TRANSLATIONS_DDL, _VOCABULARY_DDL, _NOTES_DDL]:
            conn.execute(ddl)
        conn.commit()
        logger.info("数据库已准备就绪: %s", db_path)
    except sqlite3.Error as e:
        logger.error("数据库初始化失败: %s", e)
        raise
    finally:
        conn.close()


def get_connection(db_path: str = DEFAULT_DB) -> sqlite3.Connection:
    """获取数据库连接。"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
