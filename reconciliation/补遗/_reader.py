# -*- coding: utf-8 -*-

"""
CSV 解析、行级过滤与校验。

逻辑（与原 add.py 完全一致）:
1. 是否存在《毛主席语录》必须为 TRUE
2. 标题含"毛主席语录"但不含"[毛主席语录]"
3. 用 (date, edition, content前100字) 判断是否已存在
"""

import csv
import logging
from typing import Optional

from ._config import (
    COL_DATE,
    COL_LINK,
    COL_HAS_QUOTE,
    COL_EDITION,
    COL_TITLE,
    COL_CONTENT,
    HAS_QUOTE_VALUE,
    TITLE_KEYWORD,
    TITLE_SKIP_PATTERN,
)

logger = logging.getLogger(__name__)

# ── 数据模型 ────────────────────────────────────────────────────────


class CsvRow:
    """CSV 中一行通过初步过滤后的有效数据。"""

    def __init__(
        self, date: str, edition: str, title: str, content: str, url: str
    ) -> None:
        self.date = date
        self.edition = edition
        self.title = title
        self.content = content
        self.url = url


class CsvStats:
    """导入统计。"""

    def __init__(self) -> None:
        self.total = 0
        self.inserted = 0
        self.skipped_false = 0
        self.skipped_bracket = 0
        self.skipped_exists = 0
        self.errors = 0


# ── 列名清理 ────────────────────────────────────────────────────────


def _clean_column_name(col: str) -> str:
    """去除 BOM 和首尾空格。"""
    return col.removeprefix("\ufeff").strip()


# ── 行级过滤 ────────────────────────────────────────────────────────


def _build_url(date: str, link: str) -> str:
    """如果链接为空则自动构造。"""
    if link:
        return link
    parts = date.split("-")
    if len(parts) == 3:
        return (
            f"https://cn.govopendata.com/renminribao/{parts[0]}/{parts[1]}/{parts[2]}/"
        )
    return link


def validate_and_transform(row: dict[str, str]) -> Optional[CsvRow]:
    """
    对一行 CSV 数据进行三条条件过滤，通过则返回 ``CsvRow``。

    返回 ``None`` 表示跳过（附带日志输出由调用方处理）。
    """
    date = row.get(COL_DATE, "").strip()
    if not date:
        return None

    has_quote = row.get(COL_HAS_QUOTE, "").strip().upper()
    edition = row.get(COL_EDITION, "").strip()
    title = row.get(COL_TITLE, "").strip()
    content = row.get(COL_CONTENT, "").strip()
    link = row.get(COL_LINK, "").strip()

    # 条件1
    if has_quote != HAS_QUOTE_VALUE:
        logger.info("⏭️  跳过 (FALSE): %s | %s | %s", date, edition, title)
        return None

    # 条件2a
    if TITLE_SKIP_PATTERN in title:
        logger.info(
            "⏭️  跳过 (%s): %s | %s | %s", TITLE_SKIP_PATTERN, date, edition, title
        )
        return None

    # 条件2b
    if TITLE_KEYWORD not in title:
        logger.info(
            "⏭️  跳过 (不含'%s'): %s | %s | %s", TITLE_KEYWORD, date, edition, title
        )
        return None

    # 构造 URL
    url = _build_url(date, link)

    return CsvRow(date=date, edition=edition, title=title, content=content, url=url)


# ── CSV 读取 ────────────────────────────────────────────────────────


def read_rows(csv_path: str) -> list[CsvRow]:
    """
    读取 CSV 并应用行级过滤，返回有效行列表。

    同时收集统计信息到 ``stats``。
    """
    rows: list[CsvRow] = []

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            cleaned = {_clean_column_name(k): v for k, v in raw.items()}
            row = validate_and_transform(cleaned)
            if row is not None:
                rows.append(row)

    return rows


# ── 预览 ────────────────────────────────────────────────────────────


def preview_csv(csv_path: str, limit: int = 5) -> None:
    """打印 CSV 前 N 行概览。"""
    print(f"\n📄 预览CSV: {csv_path}")
    print("=" * 80)

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = [_clean_column_name(c) for c in (reader.fieldnames or [])]
        print(f"📋 列名: {fieldnames}\n")

        for i, raw in enumerate(reader):
            if i >= limit:
                break
            cleaned = {_clean_column_name(k): v for k, v in raw.items()}
            date = cleaned.get(COL_DATE, "").strip()
            title = cleaned.get(COL_TITLE, "").strip()
            edition = cleaned.get(COL_EDITION, "").strip()
            has_quote = cleaned.get(COL_HAS_QUOTE, "").strip()
            print(f"  {date} | {edition} | {has_quote} | {title}")
