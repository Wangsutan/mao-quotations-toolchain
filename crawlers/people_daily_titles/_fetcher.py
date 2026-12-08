# -*- coding: utf-8 -*-

"""
HTTP 请求工具：通用 GET 请求与指数退避重试。

独立实现，不依赖其他爬虫包。
"""

import logging
import time
from typing import Optional

import requests

from ._config import CFG

logger = logging.getLogger(__name__)

# 复用 Session（惰性单例）
_session: Optional[requests.Session] = None


def _get_session() -> requests.Session:
    """获取（可重用的）requests Session。"""
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update(
            {
                "User-Agent": CFG.user_agent,
                # 不复用 keep-alive 连接：站点端可能挂起已建立的连接，
                # 导致后续请求长时间阻塞（poll 等待直到超时重试）
                "Connection": "close",
            }
        )
    return _session


def _reset_session() -> None:
    """丢弃当前会话（连接池中可能有被站点挂起的连接），下次请求时重建。"""
    global _session
    if _session is not None:
        try:
            _session.close()
        except Exception:  # noqa: BLE001 — 关闭失败不影响后续
            pass
    _session = None


def fetch(url: str) -> Optional[str]:
    """
    带指数退避重试的 GET 请求。

    重试次数由 ``CFG.max_retries`` 控制，重试间隔为 ``2 ** attempt`` 秒。

    Parameters
    ----------
    url : 目标 URL。

    Returns
    -------
    HTML 文本，所有重试均失败时返回 ``None``。
    """
    session = _get_session()

    for attempt in range(1, CFG.max_retries + 1):
        try:
            resp: requests.Response = session.get(url, timeout=CFG.request_timeout)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as e:
            logger.warning(
                "请求失败 (attempt %d/%d): %s - %s",
                attempt,
                CFG.max_retries,
                url,
                e,
            )
            # 连接可能已被站点端挂起：丢弃整个会话，下次用全新连接重试
            _reset_session()
            if attempt == CFG.max_retries:
                logger.error("已达到最大重试次数，放弃: %s", url)
                return None
            time.sleep(2**attempt)

    return None
