# -*- coding: utf-8 -*-

"""
配置与类型定义。

集中管理爬虫的各项参数：时间范围、关键词、请求行为、数据库路径等。
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar


@dataclass
class Config:
    """爬虫配置，所有参数集中管理。"""

    # ── 时间范围 ──────────────────────────────────────
    start_date: str = "1979-01-01"
    end_date: str = "1979-12-31"

    # ── 关键词 ─────────────────────────────────────────
    keywords: list[str] = field(default_factory=lambda: ["毛主席语录"])

    # ── 请求参数 ───────────────────────────────────────
    request_interval: float = 1.0  # 请求间隔（秒）
    request_timeout: int = 15  # 单次请求超时（秒）
    max_retries: int = 3  # 失败重试次数

    # ── URL ────────────────────────────────────────────
    base_url: str = "https://cn.govopendata.com/renminribao"

    # ── 数据库 ─────────────────────────────────────────
    db_path: Path = field(init=False)

    # ── 用户代理 ───────────────────────────────────────
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    # 包相对于项目根目录的层数（用于解析 __file__ → 项目根）
    _pkg_depth: ClassVar[int] = 2

    def __post_init__(self) -> None:
        """初始化派生字段。"""
        # 数据库路径：包目录上溯 _pkg_depth 层到项目根
        self.db_path = (
            Path(__file__).resolve().parent.parent.parent / "maozedong_quotes.db"
        )


CFG = Config()
