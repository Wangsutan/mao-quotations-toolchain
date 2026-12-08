# -*- coding: utf-8 -*-

"""
测试工具：单条 URL 提取验证。
"""

import logging
from typing import Optional

from ._config import Record
from ._fetcher import fetch_single_quote

logger = logging.getLogger(__name__)


def run_test(url: Optional[str] = None) -> None:
    """测试单个 URL 的提取效果"""
    target = url or "https://cn.govopendata.com/renminribao/1965/10/29/2/#348086"
    logger.info(f"测试URL: {target}")
    print(f"🧪 测试URL: {target}")
    print("=" * 80)

    # date/edition 硬编码 —— 与原版 test_single_url() 一致，不影响提取
    record = Record(1, "1965-10-29", "第2版", target)
    result = fetch_single_quote(record)

    if result.content:
        print("✅ 提取成功:")
        print("-" * 80)
        print(result.content)
        print("-" * 80)
        print(f"\n📝 内容长度: {len(result.content)} 字符")
        logger.info(f"测试成功，内容长度: {len(result.content)}")
    else:
        print(f"❌ 提取失败: {result.error}")
        logger.error(f"测试失败: {result.error}")
