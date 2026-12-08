# -*- coding: utf-8 -*-

"""
核心爬虫：遍历《人民日报》历史档案，发现标题包含关键词的文章并入库。

标题来源：调用 ``crawlers.people_daily_titles`` 获取某日全部文章标题
（该模块与关键词过滤完全解耦），本爬虫在自身环节按关键词筛选，
再提取正文并入库。

Public API
---------
PeopleDailyCrawler
    爬虫主类。使用方式：
        crawler = PeopleDailyCrawler(start_date, end_date)
        crawler.crawl()

run_crawler(start_date, end_date)
    便捷函数：初始化 DB → 创建爬虫 → 执行爬取。
"""

import logging
import time
from datetime import datetime, timedelta

from crawlers.people_daily_titles import ArticleTitle, get_day_titles

from ._config import CFG
from ._db import save_article
from ._fetcher import fetch
from ._parser import fetch_article_content, search_keywords

logger = logging.getLogger(__name__)


class PeopleDailyCrawler:
    """爬取《人民日报》电子版中标题包含关键词的文章。"""

    def __init__(self, start_date: str, end_date: str) -> None:
        """
        Parameters
        ----------
        start_date : 起始日期，格式 ``YYYY-MM-DD``。
        end_date   : 截止日期，格式 ``YYYY-MM-DD``。
        """
        self.start_date: str = start_date
        self.end_date: str = end_date

    # ── 单日爬取 ────────────────────────────────────────

    def crawl_date(self, date_str: str) -> None:
        """
        抓取指定日期所有版面中标题含关键词的文章。

        1. 从 ``people_daily_titles`` 获取当日全部标题（失败返回 None）
        2. 按关键词筛选标题
        3. 对每篇匹配文章尝试获取正文（通过锚点解析）
        4. 若正文获取失败则记录占位信息
        5. 保存到数据库
        """
        logger.info("正在处理日期: %s", date_str)

        titles = get_day_titles(date_str)
        if titles is None:
            logger.warning("日期页面获取失败，跳过: %s", date_str)
            return

        matched: list[tuple[ArticleTitle, str]] = []
        for t in titles:
            keyword = search_keywords(t.title)
            if keyword is not None:
                matched.append((t, keyword))

        if not matched:
            return

        for article, keyword in matched:
            content: str | None = None

            if article.anchor:
                edition_html = fetch(article.edition_url)
                if edition_html is not None:
                    content = fetch_article_content(
                        edition_html,
                        article.anchor,
                    )

            if content is None:
                content = (
                    f"（正文内容暂未获取，请访问链接查看原文）\n标题：{article.title}"
                )

            save_article(
                date=date_str,
                edition=article.edition,
                title=article.title,
                content=content,
                url=article.url,
                keyword=keyword,
            )

            anchor_info = f" (锚点: {article.anchor})" if article.anchor else ""
            logger.info(
                "✅ 发现语录文章: %s %s - %s%s",
                date_str,
                article.edition,
                article.title,
                anchor_info,
            )

            time.sleep(CFG.request_interval)

    # ── 全量爬取 ────────────────────────────────────────

    def crawl(self) -> None:
        """遍历 ``[start_date, end_date]`` 区间内的每一天。"""
        start = datetime.strptime(self.start_date, "%Y-%m-%d")
        end = datetime.strptime(self.end_date, "%Y-%m-%d")
        total_days = (end - start).days + 1
        processed = 0

        logger.info(
            "开始爬取 %s 至 %s，共 %d 天",
            self.start_date,
            self.end_date,
            total_days,
        )

        current = start
        while current <= end:
            self.crawl_date(current.strftime("%Y-%m-%d"))
            processed += 1
            if processed % 30 == 0:
                logger.info("进度: %d/%d 天", processed, total_days)
            current += timedelta(days=1)

        logger.info("爬取完成，共处理 %d 天", processed)


def run_crawler(start_date: str, end_date: str) -> None:
    """
    便捷入口：初始化数据库 → 创建爬虫 → 执行爬取。

    Parameters
    ----------
    start_date : 起始日期，格式 ``YYYY-MM-DD``。
    end_date   : 截止日期，格式 ``YYYY-MM-DD``。
    """
    from ._db import init_db  # noqa: PLC0415  — 避免循环导入

    init_db()
    crawler = PeopleDailyCrawler(start_date, end_date)
    crawler.crawl()
