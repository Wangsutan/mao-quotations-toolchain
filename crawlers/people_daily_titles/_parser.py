# -*- coding: utf-8 -*-

"""
列表页解析：从某日的《人民日报》日期页面中提取全部文章标题。

纯函数模块：不访问网络、不读取配置单例，``base_url`` 由调用方显式传入，
因此不依赖任何全局状态，可独立测试与复用。
"""

import logging
from typing import Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup  # type: ignore[import-not-found]

from ._config import ArticleTitle

logger = logging.getLogger(__name__)


def parse_date_page(html: str, date_str: str, base_url: str) -> list[ArticleTitle]:
    """
    解析某一天的日期页面，返回「全部」文章标题（不过滤关键词）。

    Parameters
    ----------
    html     : 日期页面的 HTML。
    date_str : 日期字符串 ``YYYY-MM-DD``。
    base_url : 站点根地址（用于把相对链接拼成绝对 URL）。

    Returns
    -------
    该日所有版面的全部文章条目；页面无文章时返回空列表。

    页面结构约定（cn.govopendata.com 人民日报档案）：
    - 每个 ``div.card`` 对应一个版面
    - ``div.card-header > a`` 为版面名与版面页链接
    - ``div.card-body`` 内每个 ``p.card-text > a`` 为一篇文章标题
    """
    soup = BeautifulSoup(html, "lxml")
    titles: list[ArticleTitle] = []

    for card in soup.find_all("div", class_="card"):
        # ── 版面信息 ──
        header = card.find("div", class_="card-header")
        if header is None:
            continue
        edition_link = header.find("a")
        if edition_link is None or not edition_link.get("href"):
            continue

        edition_name: str = edition_link.get_text(strip=True)
        edition_url: str = urljoin(base_url, edition_link["href"])

        # ── 版内文章列表 ──
        body = card.find("div", class_="card-body")
        if body is None:
            continue

        for p in body.find_all("p", class_="card-text"):
            link = p.find("a")
            if link is None or not link.get("href"):
                continue

            href: str = link["href"]
            anchor: Optional[str] = href.split("#")[-1] if "#" in href else None

            titles.append(
                ArticleTitle(
                    date=date_str,
                    edition=edition_name,
                    edition_url=edition_url,
                    title=link.get_text(strip=True),
                    url=urljoin(base_url, href),
                    anchor=anchor,
                )
            )

    return titles
