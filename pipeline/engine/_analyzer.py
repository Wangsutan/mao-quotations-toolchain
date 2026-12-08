"""
数据分析模块：原始数据统计、去重统计、结果打印。
"""

import logging
import re
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


def normalize_quote_content(text: Any) -> Any:
    """
    规范化语录内容：统一换行、合并空格、去除首尾空白。

    用于去重前的标准化处理。
    """
    if not text or not isinstance(text, str):
        return text

    text = text.replace("\n", " ").replace("\r", " ")
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    # 去全部标点——仅用于去重比较，不影响原文本展示
    # 相同的中文（仅标点不同）视为同一语录，合并为一条
    text = re.sub(r"[。，、；：！？.？！，、；：""''「」『』（）()【】《》〈〉—…·～\\s]", "", text)
    return text


def analyze_raw_data(df: pd.DataFrame) -> None:
    """分析原始数据的规模、长度分布等概要信息。"""
    logger.info("=" * 60)
    logger.info("📋 原始数据分析")
    logger.info("=" * 60)

    df = df.copy()
    df["content_len"] = df["content"].astype(str).str.len()
    logger.info("   总记录数: %d", len(df))
    logger.info("   内容最短: %d 字符", df["content_len"].min())
    logger.info("   内容最长: %d 字符", df["content_len"].max())
    logger.info("   内容平均长度: %.1f 字符", df["content_len"].mean())

    unique_count = df["content"].nunique()
    logger.info("   唯一内容数: %d 条", unique_count)
    logger.info("   重复内容: %d 条", len(df) - unique_count)

    if "date" in df.columns:
        logger.info("   日期范围: %s 至 %s", df["date"].min(), df["date"].max())
        logger.info("   涉及日期数: %d 天", df["date"].nunique())


def calculate_stats(df: pd.DataFrame, label: str = "语录") -> pd.DataFrame:
    """
    计算去重统计数据。

    Parameters
    ----------
    df    : 处理后待统计的 DataFrame。
    label : 统计标签（用于日志输出）。

    Returns
    -------
    以规范化内容去重后的 DataFrame，列包含：
    content, date_min, date_max, occurrence_count, date_list 等。
    """
    if df.empty:
        logger.info("   %s: 无数据", label)
        return pd.DataFrame()

    df_copy = df.copy()
    df_copy["norm_content"] = df_copy["content"].apply(normalize_quote_content)

    stats = (
        df_copy.groupby("norm_content")
        .agg(
            {
                "content": lambda x: list(x),  # type: ignore[misc]
                "date": ["min", "max", "count", lambda x: list(x)],  # type: ignore[misc]
                "title": lambda x: list(set(x)),  # type: ignore[misc]
                "url": lambda x: list(set(x)),  # type: ignore[misc]
                "type": lambda x: list(set(x)),  # type: ignore[misc]
                "is_standalone": lambda x: all(x),  # type: ignore[misc]
            }
        )
        .reset_index()
    )

    stats.columns = [
        "norm_content",
        "original_contents",
        "date_min",
        "date_max",
        "occurrence_count",
        "all_dates",
        "titles",
        "urls",
        "types",
        "is_standalone",
    ]

    # 选择最短的内容作为显示文本（通常最干净）
    stats["content"] = stats["original_contents"].apply(
        lambda contents: sorted(contents, key=len)[0]
    )
    stats["date_list"] = stats["all_dates"].apply(lambda x: sorted(set(x)) if x else [])

    cols = [
        "content",
        "norm_content",
        "date_min",
        "date_max",
        "occurrence_count",
        "date_list",
        "titles",
        "urls",
        "types",
        "is_standalone",
    ]
    stats = stats[cols]
    stats = stats.sort_values("occurrence_count", ascending=False).reset_index(
        drop=True
    )

    logger.info(
        "   %s: %d 种（去重后）, 共 %d 次",
        label,
        len(stats),
        stats["occurrence_count"].sum(),
    )
    logger.info("   去除了 %d 条重复内容", df_copy.shape[0] - len(stats))

    return stats


def print_top_results(stats: pd.DataFrame, top_n: int = 50) -> None:
    """打印出现频率最高的 TOP N 语录。"""
    if stats.empty:
        return

    logger.info("=" * 60)
    logger.info("🏆 TOP %d 语录", top_n)
    logger.info("=" * 60)

    for i, (_, row) in enumerate(stats.head(top_n).iterrows()):
        preview = row["content"]
        if len(preview) > 80:
            preview = preview[:80] + "..."
        date_range = (
            row["date_min"]
            if row["date_min"] == row["date_max"]
            else f"{row['date_min']} ~ {row['date_max']}"
        )
        logger.info(
            "   #%2d | %3d次 | %s | %s",
            i + 1,
            row["occurrence_count"],
            date_range,
            preview,
        )


def print_summary(stats: pd.DataFrame) -> None:
    """打印汇总统计信息。"""
    if stats.empty:
        return

    logger.info("=" * 60)
    logger.info("📈 汇总统计")
    logger.info("=" * 60)

    total_types = len(stats)
    total_occurrences = stats["occurrence_count"].sum()

    logger.info("   语录种类总数: %d 种", total_types)
    logger.info("   总刊发条数: %d 条", total_occurrences)
    logger.info("   平均每条刊发: %.2f 次", stats["occurrence_count"].mean())

    once = stats[stats["occurrence_count"] == 1].shape[0]
    logger.info("   只出现1次的语录: %d 种 (%.1f%%)", once, once / total_types * 100)

    more_than_10 = stats[stats["occurrence_count"] >= 10].shape[0]
    logger.info("   出现10次及以上的语录: %d 种", more_than_10)
