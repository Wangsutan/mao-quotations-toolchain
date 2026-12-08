# -*- coding: utf-8 -*-

"""
配置与类型定义。

本包职责单一：获取《人民日报》某日列表页中的「全部文章标题」。
不包含任何关键词过滤、正文提取或语录入库逻辑，可独立运行，
也可作为库被其他环节（如 ``crawlers.people_daily_quote_crawler``）调用。
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class ArticleTitle:
    """列表页中的一篇文章标题条目（全部文章，不做任何过滤）。"""

    date: str  # 日期 YYYY-MM-DD
    edition: str  # 版面名，如 "第1版"
    edition_url: str  # 版面页 URL（不含锚点）
    title: str  # 文章标题
    url: str  # 文章完整 URL（含 #锚点）
    anchor: Optional[str] = None  # 锚点，版面页内定位正文用


@dataclass
class Config:
    """本包配置，独立于其他爬虫。"""

    # ── 请求参数 ───────────────────────────────────────
    request_interval: float = 1.0  # 相邻两日之间的请求间隔（秒）
    request_timeout: int = 15  # 单次请求超时（秒）
    max_retries: int = 3  # 失败重试次数

    # ── URL ────────────────────────────────────────────
    base_url: str = "https://cn.govopendata.com/renminribao"

    # ── 用户代理 ───────────────────────────────────────
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    # ── 独立数据库（与 maozedong_quotes.db 完全分离） ──
    db_path: Path = field(init=False)

    def __post_init__(self) -> None:
        """初始化派生字段：包目录上溯 3 层到项目根。"""
        self.db_path = (
            Path(__file__).resolve().parent.parent.parent / "people_daily_titles.db"
        )


CFG = Config()
