# -*- coding: utf-8 -*-

"""
people_daily_titles — 获取《人民日报》某日列表页中的全部文章标题（独立功能）。

本包不包含任何关键词过滤、正文提取或语录入库逻辑，可单独运行：

    python -m crawlers.people_daily_titles --date 1965-01-01
    python -m crawlers.people_daily_titles --start 1965-01-01 --end 1965-01-03 --output both

可导入的公共 API：
    ArticleTitle                  — 单篇文章标题条目（dataclass）
    get_day_titles(date_str)      — 单日全部标题（获取失败返回 None）
    iter_day_titles(start, end)   — 逐日遍历日期区间
    main(argv)                    — CLI 入口
"""

from ._cli import main
from ._config import ArticleTitle
from ._core import get_day_titles, iter_day_titles

__all__ = ["ArticleTitle", "get_day_titles", "iter_day_titles", "main"]
