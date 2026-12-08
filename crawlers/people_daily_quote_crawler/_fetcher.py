# -*- coding: utf-8 -*-

"""
HTTP 请求工具：通用 GET 请求与指数退避重试。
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
        _session.headers.update({"User-Agent": CFG.user_agent})
    return _session


def fetch(url: str) -> Optional[str]:
    """
    带指数退避重试的 GET 请求。

    重试次数由 ``CFG.max_retries`` 控制，
    重试间隔为 ``2 ** attempt`` 秒。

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
            if attempt == CFG.max_retries:
                logger.error("已达到最大重试次数，放弃: %s", url)
                return None
            time.sleep(2**attempt)

    return None
