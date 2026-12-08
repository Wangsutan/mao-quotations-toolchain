# -*- coding: utf-8 -*-

"""
HTTP 请求与重试逻辑。
"""

import logging
import time
from typing import Optional

import requests

from ._config import Record, FetchResult, CFG
from ._extractor import extract_quote_content

logger = logging.getLogger(__name__)

# 复用 Session（惰性单例）
_session: Optional[requests.Session] = None


def _make_default_headers() -> dict[str, str]:
    """构造默认请求头"""
    return {
        "User-Agent": CFG.user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://cn.govopendata.com/",
        "Connection": "keep-alive",
    }


def _get_session() -> requests.Session:
    """获取（可重用的）requests Session"""
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update(_make_default_headers())
    return _session


def fetch_single_quote(record: Record) -> FetchResult:
    """获取单条语录内容，包含重试逻辑"""
    logger.info(f"开始抓取: {record.date} | {record.edition}")

    session = _get_session()
    last_error: Optional[str] = None
    date_label = f"{record.date} ({record.edition})"

    for attempt in range(1, CFG.retry_count + 1):
        try:
            resp = session.get(
                record.url, timeout=CFG.request_timeout, allow_redirects=True
            )
            resp.encoding = "utf-8"

            if resp.status_code != 200:
                msg = f"HTTP {resp.status_code}"
                logger.warning(f"{msg}: {date_label} (attempt {attempt})")
                last_error = msg
                if attempt < CFG.retry_count:
                    time.sleep(CFG.retry_delay_short)
                continue

            content, found = extract_quote_content(resp.text, record.url)
            if found and content:
                logger.info(f"✅ 成功: {date_label} (长度: {len(content)})")
                return FetchResult(
                    record.id, record.date, record.edition, content, None
                )

            last_error = "未找到语录内容"
            logger.warning(f"{last_error}: {date_label} (attempt {attempt})")
            if attempt < CFG.retry_count:
                time.sleep(CFG.retry_delay_short)

        except requests.exceptions.Timeout:
            last_error = "请求超时"
            logger.warning(f"超时 {attempt}/{CFG.retry_count}: {date_label}")
            if attempt < CFG.retry_count:
                time.sleep(CFG.retry_delay_long)

        except requests.exceptions.ConnectionError as e:
            last_error = f"连接错误: {e}"
            logger.warning(f"连接错误 {attempt}/{CFG.retry_count}: {date_label} - {e}")
            if attempt < CFG.retry_count:
                time.sleep(CFG.retry_delay_long)

        except Exception as e:
            last_error = str(e)
            logger.error(f"未知错误 {attempt}/{CFG.retry_count}: {date_label} - {e}")
            if attempt < CFG.retry_count:
                time.sleep(CFG.retry_delay_long)

    return FetchResult(
        record.id, record.date, record.edition, None, last_error or "重试失败"
    )
