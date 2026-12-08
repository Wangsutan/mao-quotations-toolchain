# -*- coding: utf-8 -*-

"""
核心编排：按日获取《人民日报》列表页的全部文章标题。

对外提供：
    get_day_titles(date_str)          — 单日全部标题
    iter_day_titles(start, end)       — 逐日遍历日期区间
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Iterator, Optional

from ._config import ArticleTitle, CFG
from ._fetcher import fetch
from ._parser import parse_date_page

logger = logging.getLogger(__name__)


def build_date_url(date_str: str) -> str:
    """构造某日的列表页 URL，如 https://cn.govopendata.com/renminribao/1965/1/1/"""
    year, month, day = date_str.split("-")
    return f"{CFG.base_url}/{year}/{month}/{day}/"


def get_day_titles(date_str: str) -> Optional[list[ArticleTitle]]:
    """
    获取某日《人民日报》的全部文章标题。

    Parameters
    ----------
    date_str : 日期字符串 ``YYYY-MM-DD``。

    Returns
    -------
    该日全部文章标题；列表页获取失败时返回 ``None``
    （与「当天无文章」的空列表区分）。
    """
    date_url = build_date_url(date_str)
    logger.info("正在获取日期列表: %s -> %s", date_str, date_url)

    html = fetch(date_url)
    if html is None:
        logger.warning("日期页面获取失败: %s", date_str)
        return None

    titles = parse_date_page(html, date_str, CFG.base_url)
    logger.info("%s 共 %d 篇文章", date_str, len(titles))
    return titles


def iter_day_titles(
    start_date: str, end_date: str
) -> Iterator[tuple[str, Optional[list[ArticleTitle]]]]:
    """
    按日遍历 ``[start_date, end_date]`` 区间，逐日产出 ``(date, titles)``。

    获取失败的日期产出 ``(date, None)``；相邻两日之间按
    ``CFG.request_interval`` 限速。
    """
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    current = start
    while current <= end:
        date_str = current.strftime("%Y-%m-%d")
        yield date_str, get_day_titles(date_str)
        if current < end:
            time.sleep(CFG.request_interval)
        current += timedelta(days=1)
