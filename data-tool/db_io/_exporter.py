"""
导出：SQLite → JSON。

从 ``classic_quotes.db`` 中读取所有表，恢复成与 APP JSON 备份相同的结构。
导出的 JSON 可用于 ``verify_io.py`` 做差异校验。
"""

import json
import logging
import os
from datetime import datetime

from ._config import DEFAULT_DB, DEFAULT_OUTPUT
from ._db import get_connection

logger = logging.getLogger(__name__)


def _export_quotes(cursor) -> list[dict]:
    """导出语录主表。"""
    cursor.execute("""
        SELECT id, text, source, created_at, tags, language,
               is_starred, authors, collection, categories
        FROM quotes
    """)
    return [
        {
            "id": qid,
            "text": text,
            "source": source or None,
            "createdAt": created_at or None,
            "tags": json.loads(tags_json) if tags_json else [],
            "language": language or "zh",
            "isStarred": bool(is_starred),
            "authors": json.loads(authors_json) if authors_json else [],
            "collections": json.loads(collection_json) if collection_json else [],
            "categories": json.loads(categories_json) if categories_json else [],
        }
        for qid, text, source, created_at, tags_json, language, is_starred, authors_json, collection_json, categories_json in cursor.fetchall()
    ]


def _export_translations(cursor) -> list[dict]:
    """导出翻译子表。"""
    cursor.execute(
        "SELECT id, quote_id, text, language, is_default, created_at, updated_at "
        "FROM translations"
    )
    return [
        {
            "id": tid,
            "quoteId": qid,
            "text": text,
            "language": lang,
            "isDefault": bool(is_default),
            "createdAt": created or None,
            "updatedAt": updated or None,
        }
        for tid, qid, text, lang, is_default, created, updated in cursor.fetchall()
    ]


def _export_vocabulary(cursor) -> list[dict]:
    """导出词汇子表。"""
    cursor.execute("SELECT id, word, quote_id, created_at, is_starred FROM vocabulary")
    return [
        {
            "id": vid,
            "word": word,
            "quoteId": qid,
            "createdAt": created or None,
            "isStarred": bool(is_starred),
        }
        for vid, word, qid, created, is_starred in cursor.fetchall()
    ]


def _export_notes(cursor) -> list[dict]:
    """导出笔记子表。"""
    cursor.execute("SELECT id, quote_id, text, created_at, updated_at FROM notes")
    return [
        {
            "id": nid,
            "quoteId": qid,
            "text": text,
            "createdAt": created or None,
            "updatedAt": updated or None,
        }
        for nid, qid, text, created, updated in cursor.fetchall()
    ]


def export_to_json(
    db_path: str = DEFAULT_DB,
    output_path: str = DEFAULT_OUTPUT,
) -> None:
    """从 ``classic_quotes.db`` 导出 JSON。"""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        quotes = _export_quotes(cursor)
        translations = _export_translations(cursor)
        vocabulary = _export_vocabulary(cursor)
        notes = _export_notes(cursor)
    finally:
        conn.close()

    output_data = {
        "version": "1.3.0",
        "exportedAt": datetime.now().isoformat(),
        "quotes": quotes,
        "vocabulary": vocabulary,
        "translations": translations,
        "notes": notes,
    }

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    logger.info(
        "导出完成：语录 %d 条，翻译 %d 条，词汇 %d 条，笔记 %d 条 → %s",
        len(quotes),
        len(translations),
        len(vocabulary),
        len(notes),
        output_path,
    )
