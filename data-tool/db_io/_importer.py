"""
导入：JSON → SQLite。

从 APP 的 JSON 备份中读取语录、翻译、词汇、笔记，
按 ``--skip-collection`` 跳过不需要的 collection，
其余逐条写入 SQLite。
"""

import json
import logging
import os
from typing import Optional

from ._config import DEFAULT_INPUT, DEFAULT_SKIP_COLLECTIONS
from ._db import init_db, get_connection

logger = logging.getLogger(__name__)


def _group_by_quote(
    items: list[dict],
    key: str = "quoteId",
) -> dict[str, list[dict]]:
    """按 quote_id 分组关联数据。"""
    grouped: dict[str, list[dict]] = {}
    for item in items:
        qid = item.get(key)
        if qid:
            grouped.setdefault(qid, []).append(item)
    return grouped


def _insert_quote_with_relations(
    conn,
    quote: dict,
    trans_by_quote: dict,
    vocab_by_quote: dict,
    notes_by_quote: dict,
) -> None:
    """插入一条语录及其关联的翻译、词汇、笔记。"""
    qid = quote.get("id")
    if not qid:
        return

    collections = quote.get("collections", [])

    conn.execute(
        """
        INSERT OR REPLACE INTO quotes
        (id, text, source, created_at, tags, language, is_starred,
         authors, collection, categories)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            qid,
            quote.get("text", ""),
            quote.get("source", ""),
            quote.get("createdAt", ""),
            json.dumps(quote.get("tags", []), ensure_ascii=False),
            quote.get("language", "zh"),
            1 if quote.get("isStarred", False) else 0,
            json.dumps(quote.get("authors", []), ensure_ascii=False),
            json.dumps(collections, ensure_ascii=False),
            json.dumps(quote.get("categories", []), ensure_ascii=False),
        ),
    )

    for trans in trans_by_quote.get(qid, []):
        conn.execute(
            """
            INSERT OR REPLACE INTO translations
            (id, quote_id, text, language, is_default, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
            (
                trans.get("id", ""),
                qid,
                trans.get("text", ""),
                trans.get("language", "en"),
                1 if trans.get("isDefault", False) else 0,
                trans.get("createdAt", ""),
                trans.get("updatedAt", ""),
            ),
        )

    for vocab in vocab_by_quote.get(qid, []):
        conn.execute(
            """
            INSERT OR REPLACE INTO vocabulary
            (id, word, quote_id, created_at, is_starred)
            VALUES (?, ?, ?, ?, ?)
        """,
            (
                vocab.get("id", ""),
                vocab.get("word", ""),
                qid,
                vocab.get("createdAt", ""),
                1 if vocab.get("isStarred", False) else 0,
            ),
        )

    for note in notes_by_quote.get(qid, []):
        conn.execute(
            """
            INSERT OR REPLACE INTO notes
            (id, quote_id, text, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
        """,
            (
                note.get("id", ""),
                qid,
                note.get("text", ""),
                note.get("createdAt", ""),
                note.get("updatedAt", ""),
            ),
        )


def import_from_json(
    json_path: str = DEFAULT_INPUT,
    db_path: str | None = None,
    skip_collections: Optional[list[str]] = None,
) -> None:
    """
    从 JSON 导入语录到 ``classic_quotes.db``。

    跳过 ``collections`` 中包含 ``skip_collections`` 中任意名称的条目。
    """
    from ._config import DEFAULT_DB

    db_path = db_path or DEFAULT_DB
    skip_collections = skip_collections or DEFAULT_SKIP_COLLECTIONS

    if not os.path.exists(json_path):
        logger.error("输入文件不存在: %s", json_path)
        return

    init_db(db_path)

    conn = get_connection(db_path)

    # ── 清理将要导入的 collection 的旧数据（避免脏数据残留）──
    #     读取导入文件的 collection，从数据库中删除匹配的历史记录。
    with open(json_path, "r", encoding="utf-8") as f:
        _preview = json.load(f)
    _incoming_collections: set[str] = set()
    for _q in _preview.get("quotes", []):
        for _c in _q.get("collections", []):
            _json_c = json.dumps([_c], ensure_ascii=False)
            _incoming_collections.add(_json_c)
    for _col in _incoming_collections:
        _deleted = conn.execute("DELETE FROM quotes WHERE collection = ?", (_col,)).rowcount
        if _deleted:
            logger.info("🗑️ 已清理旧数据: %s (%d 条)", _col, _deleted)
    conn.commit()

    data = _preview
    quotes_data = data.get("quotes", [])
    trans_by_quote = _group_by_quote(data.get("translations", []))
    vocab_by_quote = _group_by_quote(data.get("vocabulary", []))
    notes_by_quote = _group_by_quote(data.get("notes", []))

    inserted = 0
    skipped = 0

    try:
        for quote in quotes_data:
            collections = quote.get("collections", [])
            if any(skip in collections for skip in skip_collections):
                skipped += 1
                continue
            _insert_quote_with_relations(
                conn,
                quote,
                trans_by_quote,
                vocab_by_quote,
                notes_by_quote,
            )
            inserted += 1
        conn.commit()
    finally:
        conn.close()

    logger.info(
        "导入完成：总 %d 条，跳过 %d 条，插入 %d 条",
        len(quotes_data),
        skipped,
        inserted,
    )
