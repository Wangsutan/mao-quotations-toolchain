# -*- coding: utf-8 -*-

"""
文章统计：版面 + 字数。

从 ``day_titles`` 选取文章（可按主题关键词过滤），按版面页分组抓取
（同一版面页只请求一次），按锚点提取正文，统计字数，写入
``article_stats`` 表，供后续数据分析。

字数口径：
- ``char_count``  — 正文非空白字符数（含标点，已剔除标题行与页面噪音行）
- ``hanzi_count`` — 正文汉字数
"""

import logging
import re
import sqlite3
import time
from pathlib import Path
from typing import Iterable, NamedTuple, Optional

from bs4 import BeautifulSoup  # type: ignore[import-not-found]

from ._config import ArticleTitle, CFG
from ._fetcher import fetch

logger = logging.getLogger(__name__)

# ── 噪音行（与 get_quotes 口径一致） ─────────────────────────
_NOISE_RE = re.compile(r"^第\d+版\(\)")
_NOISE_LINES = {"专栏：", "专栏:", "毛主席语录"}
_WS_RE = re.compile(r"\s+")
_HANZI_RE = re.compile(r"[\u4e00-\u9fff]")


class StatsResult(NamedTuple):
    """一次统计运行的结果。"""

    requested: int  # 待统计文章数
    done: int  # 成功统计数
    no_text: int  # 版面页已取但按锚点提取不到正文
    failed_editions: int  # 版面页抓取失败
    skipped: int  # 已存在跳过


# ── 正文提取 ──────────────────────────────────────────────────


def _clean_body(text: str, title: str) -> str:
    """过滤页面噪音行；首行若与文章标题相同则剔除。"""
    lines: list[str] = []
    for line in (x.strip() for x in text.split("\n")):
        if not line or _NOISE_RE.match(line) or line in _NOISE_LINES:
            continue
        lines.append(line)
    # 标题行剔除：正文首行去掉空白后与标题一致
    title_compact = _WS_RE.sub("", title)
    if lines and _WS_RE.sub("", lines[0]) == title_compact:
        lines = lines[1:]
    return "\n".join(lines)


def extract_body(edition_html: str, anchor: str) -> Optional[str]:
    """
    按锚点从版面页提取文章正文。

    策略：
    1. 按 ``id=anchor`` 定位（线上为 ``<h2 id=anchor>`` 标题）
    2. 取其 ``<article>`` 父容器，优先取 ``div.content-body``
    3. 取不到正文时返回 ``None``
    """
    soup = BeautifulSoup(edition_html, "lxml")

    elem = soup.find(id=anchor)
    if elem is None:
        return None

    article = elem.find_parent("article")
    if article is not None:
        body = article.find("div", class_="content-body")
        src = body if body is not None else article
        return src.get_text(separator="\n", strip=True)

    return elem.get_text(separator="\n", strip=True)


def count_chars(text: str) -> tuple[int, int]:
    """返回 (非空白字符数, 汉字数)。"""
    compact = _WS_RE.sub("", text)
    return len(compact), len(_HANZI_RE.findall(text))


# ── 独立数据库：article_stats 表 ──────────────────────────────

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS article_stats (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    date        TEXT    NOT NULL,
    edition     TEXT    NOT NULL,
    title       TEXT    NOT NULL,
    url         TEXT    NOT NULL UNIQUE,
    anchor      TEXT,
    edition_url TEXT    NOT NULL,
    char_count  INTEGER,
    hanzi_count INTEGER,
    content     TEXT,
    fetched_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

_INSERT_OR_IGNORE_SQL = """
INSERT OR IGNORE INTO article_stats
    (date, edition, title, url, anchor, edition_url, char_count, hanzi_count, content)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def init_stats_table(db_path: Path) -> None:
    """初始化 article_stats 表（幂等）。"""
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(_CREATE_TABLE_SQL)
        conn.commit()
        logger.info("article_stats 表初始化完成: %s", db_path)
    except sqlite3.Error as e:
        logger.error("article_stats 表初始化失败: %s", e)
        raise
    finally:
        conn.close()


def _save_one(
    db_path: Path,
    t: ArticleTitle,
    char_count: Optional[int],
    hanzi_count: Optional[int],
    content: Optional[str],
) -> bool:
    """保存单条统计；返回 True 表示新增，False 表示已存在跳过。"""
    conn = sqlite3.connect(str(db_path))
    try:
        cursor = conn.execute(
            _INSERT_OR_IGNORE_SQL,
            (
                t.date,
                t.edition,
                t.title,
                t.url,
                t.anchor,
                t.edition_url,
                char_count,
                hanzi_count,
                content,
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.Error as e:
        conn.rollback()
        logger.error("统计写入失败: %s | %s", t.url, e)
        raise
    finally:
        conn.close()


# ── 编排 ──────────────────────────────────────────────────────


def collect_stats(
    records: Iterable[ArticleTitle],
    db_path: Path,
    request_interval: Optional[float] = None,
) -> StatsResult:
    """
    对文章列表统计字数并入库。

    - 已入库（url 唯一）的文章直接跳过，不再请求版面页——断点续跑高效
    - 按 ``edition_url`` 分组，同一版面页只请求一次
    """
    init_stats_table(db_path)
    interval = (
        request_interval if request_interval is not None else CFG.request_interval
    )

    # 已统计的 url（跳过，不请求）
    conn = sqlite3.connect(str(db_path))
    try:
        done_urls = {r[0] for r in conn.execute("SELECT url FROM article_stats")}
    finally:
        conn.close()

    # 按版面页分组（只保留未统计的文章）
    by_edition: dict[str, list[ArticleTitle]] = {}
    skipped = 0
    for t in records:
        if not t.anchor:
            logger.warning("无锚点，跳过: %s %s", t.date, t.title)
            continue
        if t.url in done_urls:
            skipped += 1
            continue
        by_edition.setdefault(t.edition_url, []).append(t)

    result = StatsResult(
        requested=sum(len(v) for v in by_edition.values()),
        done=0,
        no_text=0,
        failed_editions=0,
        skipped=skipped,
    )
    total_editions = len(by_edition)
    processed_editions = 0

    for edition_url, arts in by_edition.items():
        processed_editions += 1
        html = fetch(edition_url)
        if html is None:
            result = result._replace(failed_editions=result.failed_editions + 1)
            logger.warning(
                "版面页抓取失败(%d/%d): %s",
                processed_editions,
                total_editions,
                edition_url,
            )
            continue

        for t in arts:
            anchor = t.anchor
            if anchor is None:
                continue  # 防御：分组时已过滤，正常不会走到
            body = extract_body(html, anchor)
            if body is None:
                _save_one(db_path, t, None, None, None)
                result = result._replace(no_text=result.no_text + 1)
                logger.warning("按锚点提取不到正文: %s %s", t.date, t.title)
                continue

            body = _clean_body(body, t.title)
            char_count, hanzi_count = count_chars(body)
            inserted = _save_one(db_path, t, char_count, hanzi_count, body)
            if inserted:
                result = result._replace(done=result.done + 1)
            else:
                result = result._replace(skipped=result.skipped + 1)

        time.sleep(interval)

    logger.info(
        "统计完成: 请求 %d 篇 / 成功 %d / 无正文 %d / 版面失败 %d / 已存在跳过 %d",
        result.requested,
        result.done,
        result.no_text,
        result.failed_editions,
        result.skipped,
    )
    return result


def load_theme_patterns(toml_path: Path) -> list[str]:
    """从主题关键词 TOML 读取全部关键词（core + extended）。"""
    import tomllib

    with toml_path.open("rb") as f:
        cfg = tomllib.load(f)
    return [p for g in cfg["group"] for p in g["patterns"]]
