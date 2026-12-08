# -*- coding: utf-8 -*-

"""
配置与类型定义。
"""

from dataclasses import dataclass
from typing import NamedTuple, Optional


class Record(NamedTuple):
    """一条待处理的文章记录"""

    id: int
    date: str
    edition: str
    url: str


class FetchResult(NamedTuple):
    """一条文章的爬取结果"""

    id: int
    date: str
    edition: str
    content: Optional[str]
    error: Optional[str]


@dataclass
class Config:
    """爬虫配置，所有参数集中管理"""

    batch_size: int = 10
    max_workers: int = 5
    request_timeout: int = 30
    retry_count: int = 2
    retry_delay_short: float = 2.0
    retry_delay_long: float = 3.0
    inter_batch_delay: float = 2.0
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )


CFG = Config()
