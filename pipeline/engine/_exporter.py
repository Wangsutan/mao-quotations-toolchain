"""
结果导出模块：保存分析结果到 ``output/`` 目录下的 CSV 文件。
"""

import logging

import pandas as pd

from ._analyzer import calculate_stats, normalize_quote_content

logger = logging.getLogger(__name__)


def save_results(
    df_processed: pd.DataFrame,
    df_multi: pd.DataFrame,
    df_split: pd.DataFrame,
    df_merged: pd.DataFrame,
) -> None:
    """
    保存分析结果到 ``output/`` 目录下的 CSV 文件。

    输出 4 个文件：
    - output/语录统计分析_整理版.csv
    - output/语录TOP50.csv
    - output/语录详细清单_合并后.csv
    - output/多行语录_待审核.csv
    """
    logger.info("=" * 60)
    logger.info("💾 保存结果")
    logger.info("=" * 60)

    stats = calculate_stats(df_processed, "全部语录")

    if not stats.empty:
        _save_stats_csv(stats)
        _save_top50_csv(stats)

    if not df_processed.empty:
        _save_detail_csv(df_processed)

    if not df_multi.empty:
        _save_multi_csv(df_multi)

    logger.info("")
    logger.info("📁 输出文件说明 (output/ 目录):")
    logger.info("   📄 output/语录统计分析_整理版.csv - 完整统计（自动去重）")
    logger.info("   📄 output/语录TOP50.csv - 高频语录TOP50")
    logger.info("   📄 output/语录详细清单_合并后.csv - 所有语录详细清单（已去重）")
    logger.info("   📄 output/多行语录_待审核.csv - 多行语录（仅供参考）")


def _prepare_export_df(stats: pd.DataFrame) -> pd.DataFrame:
    """为 CSV 导出准备 DataFrame（格式化列名和来源信息）。"""
    df = stats.copy()
    df["来源"] = df["titles"].apply(lambda x: " | ".join(x) if x else "")
    df["URL"] = df["urls"].apply(lambda x: " | ".join(x) if x else "")
    df["日期列表"] = df["date_list"].apply(lambda x: " | ".join(x) if x else "")
    df["类型列表"] = df["types"].apply(lambda x: " | ".join(x) if x else "")
    return df


def _save_stats_csv(stats: pd.DataFrame) -> None:
    """保存完整统计 CSV。"""
    df = _prepare_export_df(stats)
    cols = [
        "content",
        "date_min",
        "date_max",
        "occurrence_count",
        "日期列表",
        "来源",
        "URL",
        "类型列表",
        "is_standalone",
    ]
    df = df[cols]
    df.columns = [
        "content",
        "最早出现",
        "最晚出现",
        "出现次数",
        "所有日期",
        "来源",
        "URL",
        "类型",
        "是否独立语录",
    ]
    df.to_csv("output/语录统计分析_整理版.csv", index=False, encoding="utf-8-sig")
    logger.info("   ✅ 语录统计分析_整理版.csv (%d 种)", len(stats))


def _save_top50_csv(stats: pd.DataFrame) -> None:
    """保存 TOP50 CSV。"""
    top = _prepare_export_df(stats.head(50))
    cols = [
        "content",
        "date_min",
        "date_max",
        "occurrence_count",
        "日期列表",
        "来源",
        "URL",
        "类型列表",
        "is_standalone",
    ]
    top = top[cols]
    top.columns = [
        "content",
        "最早出现",
        "最晚出现",
        "出现次数",
        "所有日期",
        "来源",
        "URL",
        "类型",
        "是否独立语录",
    ]
    top.to_csv("output/语录TOP50.csv", index=False, encoding="utf-8-sig")
    logger.info("   ✅ 语录TOP50.csv")


def _save_detail_csv(df_processed: pd.DataFrame) -> None:
    """保存去重后的语录详细清单 CSV。"""
    df_temp = df_processed.copy()
    df_temp["norm_content"] = df_temp["content"].apply(normalize_quote_content)
    df_dedup = df_temp.drop_duplicates(subset=["norm_content"], keep="first")
    df_dedup = df_dedup.drop(columns=["norm_content"])

    detail = df_dedup[
        ["content", "date", "title", "url", "type", "is_standalone"]
    ].copy()
    detail.columns = ["content", "date", "title", "url", "类型", "是否独立语录"]
    detail.to_csv("output/语录详细清单_合并后.csv", index=False, encoding="utf-8-sig")
    logger.info("   ✅ 语录详细清单_合并后.csv (%d 条)", len(detail))
    logger.info("      去重前: %d 条，去重后: %d 条", len(df_processed), len(detail))


def _save_multi_csv(df_multi: pd.DataFrame) -> None:
    """保存多行语录 CSV。"""
    df_save = df_multi[
        ["content", "date", "title", "url", "line_count", "lines"]
    ].copy()
    df_save.to_csv("output/多行语录_待审核.csv", index=False, encoding="utf-8-sig")
    logger.info("   ✅ 多行语录_待审核.csv (%d 条)", len(df_multi))
