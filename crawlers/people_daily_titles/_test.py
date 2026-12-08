# -*- coding: utf-8 -*-

"""
冒烟测试：抓取单日标题并打印统计。
"""

import logging
from datetime import datetime
from typing import Optional

from ._core import get_day_titles

logger = logging.getLogger(__name__)


def run_test(date_str: Optional[str] = None) -> None:
    """抓取单日（默认今天）并打印标题统计与前 10 条。"""
    d = date_str or datetime.now().strftime("%Y-%m-%d")
    titles = get_day_titles(d)

    if titles is None:
        print(f"获取失败: {d}")
        return

    print(f"{d}: 共 {len(titles)} 篇文章")
    for t in titles[:10]:
        print(f"  [{t.edition}] {t.title}  {t.url}")
