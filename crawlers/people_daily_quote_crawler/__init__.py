# -*- coding: utf-8 -*-

"""
people_daily_quote_crawler — 爬取《人民日报》电子版中的毛主席语录。

可导入的公共 API：
    run_crawler(start_date, end_date)    — 执行完整爬取流程
    main(argv)                           — CLI 入口

用法：
    python -m crawlers.people_daily_quote_crawler
    python -m crawlers.people_daily_quote_crawler --start 1965-01-01 --end 1966-12-31
"""

from ._crawler import run_crawler
from ._cli import main

__all__ = ["run_crawler", "main"]
