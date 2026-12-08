# -*- coding: utf-8 -*-

"""
HTML 页面解析：关键词搜索、正文提取。

注：日期列表页 → 全部文章标题的解析已独立到
``crawlers/people_daily_titles``（无关键词过滤），本模块只保留
爬虫自身所需的关键词匹配与正文提取逻辑。
"""

import logging
from typing import Optional

from bs4 import BeautifulSoup  # type: ignore[import-not-found]

from ._config import CFG

logger = logging.getLogger(__name__)


def search_keywords(text: str) -> Optional[str]:
    """
    检查文本是否包含配置的关键词。

    Returns
    -------
    匹配到的关键词，若无匹配则返回 ``None``。
    """
    for kw in CFG.keywords:
        if kw in text:
            return kw
    return None


def fetch_article_content(edition_html: str, anchor: str) -> Optional[str]:
    """
    从版面页面中根据锚点获取文章正文。

    策略：
    1. 按 ``id=anchor`` 查找元素
    2. 查找 ``a[href=#anchor]``，取其最近块级父容器

    Parameters
    ----------
    edition_html : 版面页的 HTML。
    anchor       : URL 中的锚点（不含 ``#``）。

    Returns
    -------
    正文文本，无法提取时返回 ``None``。
    """
    if not anchor:
        return None

    soup = BeautifulSoup(edition_html, "lxml")

    # 策略1：直接通过 id 查找
    elem = soup.find(id=anchor)
    if elem is not None:
        return elem.get_text(separator="\n", strip=True)

    # 策略2：查找 a[href=#anchor]，取最近块级父容器
    anchor_tag = soup.find("a", href=f"#{anchor}")
    if anchor_tag is None:
        return None

    parent = anchor_tag.parent
    if parent is None:
        return None

    if parent.name in ("p", "div", "section"):
        return parent.get_text(separator="\n", strip=True)

    for ancestor in parent.parents:
        if ancestor.name in ("div", "section", "article", "p"):
            return ancestor.get_text(separator="\n", strip=True)

    return None
