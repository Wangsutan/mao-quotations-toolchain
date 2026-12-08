# -*- coding: utf-8 -*-

"""
HTML 解析与语录内容提取。
"""

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup  # type: ignore[import-not-found]

logger = logging.getLogger(__name__)

_NOISE_RE = re.compile(r"^第\d+版\(\)")


def _is_noise_line(line: str) -> bool:
    """判断是否为需要丢弃的噪音行"""
    return (
        not line
        or bool(_NOISE_RE.match(line))
        or line in ("专栏：", "专栏:", "毛主席语录")
    )


def _clean_extracted_lines(lines: list[str]) -> list[str]:
    """从原始文本行中过滤噪音，返回干净内容行"""
    return [line for line in (x.strip() for x in lines) if not _is_noise_line(line)]


def _extract_from_article(soup: BeautifulSoup, url: str) -> tuple[Optional[str], bool]:
    """方法1/2: 从 article.content-section 或其父级提取"""
    for heading in soup.find_all(["h1", "h2", "h3"], class_="content-heading"):
        if "毛主席语录" not in heading.get_text(strip=True):
            continue
        article = heading.find_parent("article")
        if not article:
            continue
        body = article.find("div", class_="content-body")
        if not body:
            continue
        raw = body.get_text(separator="\n", strip=True)
        clean = _clean_extracted_lines(raw.split("\n"))
        if clean:
            return "\n".join(clean), True
    return None, False


def _extract_from_content_body(
    soup: BeautifulSoup, url: str
) -> tuple[Optional[str], bool]:
    """方法3: 从任意 content-body 容器中文本搜索"""
    for div in soup.find_all("div", class_="content-body"):
        text = div.get_text(separator="\n", strip=True)
        if "毛主席语录" not in text:
            continue
        clean = _clean_extracted_lines(text.split("\n"))
        if clean:
            return "\n".join(clean), True
    return None, False


def extract_quote_content(html_content: str, url: str) -> tuple[Optional[str], bool]:
    """
    从 HTML 中提取 '毛主席语录' 标题下的正文内容。
    返回 (内容, 是否找到)。
    """
    try:
        soup = BeautifulSoup(html_content, "html.parser")

        result, found = _extract_from_article(soup, url)
        if found and result:
            logger.debug(f"方法1/2成功提取: {url}")
            return result, True

        result, found = _extract_from_content_body(soup, url)
        if found and result:
            logger.debug(f"方法3成功提取: {url}")
            return result, True

        return None, False
    except Exception as e:
        logger.error(f"提取内容时出错: {e}")
        return None, False
