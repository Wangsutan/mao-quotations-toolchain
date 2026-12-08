"""
数据处理流水线编排：清洗 → 排除 → 合并 → 拆分 → 分类。

核心逻辑是两轮处理（two-pass）：
  Pass 1：快速过一遍数据，建立"已知语录"索引
  Pass 2：利用索引做更智能的拆分决策，同时做合并/拆分/分类

为什么要两轮？
  拆分判断依赖一个"已知语录"的集合——如果能匹配已有的单条语录，
  就说明一段多行文本确实包含多条独立语录。但这个集合在第一次处理
  之前不存在，所以需要先粗处理一遍来构建它。
"""

import logging
import re
from typing import Any

import pandas as pd

from ._cleaner import clean_content, is_standalone_quote, remove_title_lines
from ._splitter import (
    apply_merge,
    build_existing_quote_index,
    split_by_hybrid,
    split_by_pattern,
)

logger = logging.getLogger(__name__)


def process_data(
    df: pd.DataFrame, config: dict[str, Any]
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """
    完整数据处理流水线。

    流水线阶段（按顺序）：
    1. ``clean_content()`` — 清洗每条原始内容（去引号、去书名号噪音）
    2. ``exclude_patterns`` 正则匹配 — 排除整条噪音内容
    3. ``remove_title_lines()`` — 对多行内容逐行删除标题/出处行
    4. 两轮拆分（Pass 1 建索引 → Pass 2 正式拆分）
    5. 分类标注：单行 / 拆分 / 多行
    6. 返回 4 个 DataFrame + 3 个操作日志

    Parameters
    ----------
    df     : 原始 DataFrame。
             必须含 ``content``、``date``、``title``、``url`` 列。
    config : 配置字典。
             从 ``config.load_config()`` 获取，结构参见 ``config_default.json``。

    Returns
    -------
    元组 ``(df_processed, df_multi, df_split, df_merged,
           merge_log, split_log, title_removed_log)``
    """
    logger.info("=" * 60)
    logger.info("🔧 处理数据")
    logger.info("=" * 60)

    # ── 从配置读取各规则列表 ──
    # 这些规则定义在 config_default.json 中，用户可通过修改
    # quote_config.json 来定制，无需改动代码
    special_title_patterns: list[str] = config.get("special_title_patterns", [])
    merge_patterns: list[dict[str, str]] = config.get("merge_patterns", [])
    split_patterns: list[str] = config.get("split_by_line_patterns", [])
    exclude_patterns: list[str] = config.get("exclude_patterns", [])
    standalone_patterns: list[str] = config.get("standalone_patterns", [])

    # ── 计数器（用于最终日志输出）──
    original_count = len(df)
    excluded_count = 0
    merge_count = 0
    split_by_existing_count = 0
    split_by_pattern_count = 0
    multi_line_count = 0

    # ── 阶段 1：内容清洗 ──
    #     对每条原始 HTML 正文做初步清洗，去掉引号包裹、书名号噪音等。
    #     清洗后为空的行直接丢弃（比如纯书名行、纯出处行）。
    df = df.copy()
    df["content_cleaned"] = df["content"].astype(str).apply(clean_content)
    df = df[df["content_cleaned"] != ""]

    # ── 结果容器 ──
    #     后续处理中逐步填充这些列表，最后转为 DataFrame
    processed_records: list[dict[str, Any]] = []
    multi_line_records: list[dict[str, Any]] = []
    split_records: list[dict[str, Any]] = []
    merged_records: list[dict[str, Any]] = []
    merge_log: list[dict[str, Any]] = []
    split_log: list[dict[str, Any]] = []
    title_removed_log: list[dict[str, Any]] = []

    # ── 阶段 2：排除 + 移标题行 ──
    #     先排除整条噪音（exclude_patterns），再对多行内容逐行删除标题/出处行。
    #     结果存入 temp_contents 供后续两轮处理共用。
    temp_contents: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        content: str = row["content_cleaned"]

        # 排除：匹配 exclude_patterns 中任意正则的内容整条丢弃
        # 这些通常是纯排版残留（如"专栏：毛主席语录"）
        if any(re.match(p, content) for p in exclude_patterns):
            excluded_count += 1
            continue

        # 移标题行：逐行检查，删除匹配 special_title_patterns 的行
        # 比如"《关于正确处理人民内部矛盾的问题》"这样的出处行
        content = remove_title_lines(content, special_title_patterns)
        if not content:
            continue

        temp_contents.append(
            {
                "content": content,
                "date": row["date"],
                "title": row["title"],
                "url": row["url"],
                "original": row["content_cleaned"],
            }
        )

    # ════════════════════════════════════════════════════════════
    # Pass 1：构建已有语录索引
    # ════════════════════════════════════════════════════════════
    #
    # 为什么要 Pass 1？
    #   split_by_hybrid() 的"基于已有语录匹配拆分"策略需要一个
    #   已知语录集合（quote_set）来比对。这个集合从已经过合并+拆分
    #   处理的数据中提取。所以先用简单策略过一遍，提取单条语录文本。
    #
    # 注意：Pass 1 只用了 split_by_pattern()（正则模式拆分），
    #       没有用 split_by_existing_quotes()——因为索引还不存在。
    #
    initial_processed: list[dict[str, Any]] = []
    for item in temp_contents:
        content = item["content"]

        # 先尝试合并（把"领导我们事业的核心力量是中国共产党。
        #              指导我们思想的理论基础是马克思列宁主义。"
        #              这种被 HTML 分行切断的一条语录粘回去）
        merged = apply_merge(content, merge_patterns)

        # 先按 \\n 拆分多行文本，再对每行尝试模式拆分（含单行拼接）
        segments_to_append: list[str] = []
        raw_lines = merged.split("\n") if "\n" in merged else [merged]
        for raw_line in raw_lines:
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            # 对每行尝试模式拆分
            success, split_parts = split_by_pattern(raw_line, split_patterns)
            if success and len(split_parts) >= 2:
                segments_to_append.extend(split_parts)
            else:
                segments_to_append.append(raw_line)

        for seg in segments_to_append:
            if seg:
                initial_processed.append(
                    {
                        "content": seg,
                        "date": item["date"],
                        "title": item["title"],
                        "url": item["url"],
                        "type": "拆分",
                    }
                )

    # 从 Pass 1 结果中构建 quote_set（去重后的语录文本集合）
    df_initial = (
        pd.DataFrame(initial_processed) if initial_processed else pd.DataFrame()
    )
    quote_set = build_existing_quote_index(df_initial)

    # ════════════════════════════════════════════════════════════
    # Pass 2：正式处理
    # ════════════════════════════════════════════════════════════
    #
    # 现在 quote_set 已可用，split_by_hybrid() 可以执行所有三种
    # 拆分策略（独立语录→已有索引匹配→配置模式匹配）。
    #
    # 对每条记录：合并 → 尝试拆分（利用索引）→ 未拆分的多行保留
    #
    for item in temp_contents:
        content = item["content"]

        # ── 合并 ──
        # 再次合并（跟 Pass 1 逻辑一致），结果会进入 merge_log 以便追溯
        merged_content = apply_merge(content, merge_patterns)
        if merged_content != content:
            merge_count += 1
            merge_log.append(
                {
                    "original": content,
                    "merged": merged_content,
                    "date": item["date"],
                    "url": item["url"],
                }
            )
            content = merged_content
            merged_records.append(
                {
                    "content": content,
                    "date": item["date"],
                    "title": item["title"],
                    "url": item["url"],
                    "original": item["original"],
                }
            )

        if not content:
            continue

        # ── 拆分 ──
        # 跳过已合并的文本（避免合并→拆分来回撤销）
        _was_merged = any(content == m["target"] for m in merge_patterns if m.get("target", ""))
        if _was_merged:
            # 已合并：直接作为单条语录写入
            processed_records.append({
                "content": content,
                "date": item["date"],
                "title": item["title"],
                "url": item["url"],
                "type": "单行(已合并)",
                "is_standalone": True,
            })
            continue

        should_split, split_lines, split_method = split_by_hybrid(
            content,
            merge_patterns,
            split_patterns,
            quote_set,
            standalone_patterns,
        )

        if should_split and len(split_lines) >= 2:
            # 拆分成功：每条作为独立语录写入 processed_records
            if "已有语录" in split_method:
                split_by_existing_count += 1
            else:
                split_by_pattern_count += 1

            split_log.append(
                {
                    "original": content,
                    "split_into": split_lines,
                    "method": split_method,
                    "date": item["date"],
                    "url": item["url"],
                }
            )
            for line in split_lines:
                if line:
                    processed_records.append(
                        {
                            "content": line,
                            "date": item["date"],
                            "title": item["title"],
                            "url": item["url"],
                            "type": f"拆分({split_method})",
                            "is_standalone": is_standalone_quote(
                                line, standalone_patterns
                            ),
                        }
                    )
                    split_records.append(
                        {
                            "content": line,
                            "date": item["date"],
                            "title": item["title"],
                            "url": item["url"],
                            "original_full": content,
                            "split_method": split_method,
                        }
                    )
            # 跳过后续的多行/单行逻辑
            continue

        # ── 未拆分的多行 → 直接作为完整条目加入 ──
        # 这些是自动拆分失败、需要人工审核的（后续导出到"多行语录_待审核.csv"）
        if "\n" in content:
            multi_line_count += 1
            processed_records.append(
                {
                    "content": content,
                    "date": item["date"],
                    "title": item["title"],
                    "url": item["url"],
                    "type": "多行",
                    "is_standalone": True,
                }
            )
            lines = [ln.strip() for ln in content.split("\n") if ln.strip()]
            multi_line_records.append(
                {
                    "content": content,
                    "date": item["date"],
                    "title": item["title"],
                    "url": item["url"],
                    "line_count": len(lines),
                    "lines": " | ".join(lines),
                }
            )
        else:
            # ── 单行 ──
            processed_records.append(
                {
                    "content": content,
                    "date": item["date"],
                    "title": item["title"],
                    "url": item["url"],
                    "type": "单行",
                    "is_standalone": is_standalone_quote(content, standalone_patterns),
                }
            )

    # ── 转 DataFrame ──
    # 空 DataFrame 用于后续流程的一致性（调用方不必做 None 检查）
    df_processed = (
        pd.DataFrame(processed_records) if processed_records else pd.DataFrame()
    )
    df_multi = (
        pd.DataFrame(multi_line_records) if multi_line_records else pd.DataFrame()
    )
    df_split = pd.DataFrame(split_records) if split_records else pd.DataFrame()
    df_merged = pd.DataFrame(merged_records) if merged_records else pd.DataFrame()

    _log_summary(
        original_count,
        len(df),
        excluded_count,
        len(title_removed_log),
        merge_count,
        split_by_existing_count,
        split_by_pattern_count,
        multi_line_count,
        len(df_processed),
    )

    return (
        df_processed,
        df_multi,
        df_split,
        df_merged,
        merge_log,
        split_log,
        title_removed_log,
    )


def _log_summary(
    original: int,
    cleaned: int,
    excluded: int,
    title_removed: int,
    merged: int,
    split_existing: int,
    split_pattern: int,
    multi: int,
    total: int,
) -> None:
    """打印处理摘要，输出到日志用于人工复核。"""
    logger.info("   原始记录数: %d", original)
    logger.info("   清洗后记录数: %d", cleaned)
    logger.info("   被排除记录: %d", excluded)
    logger.info("   🗑️ 移除标题行: %d 次", title_removed)
    logger.info("   🔗 合并操作: %d 次", merged)
    logger.info("   ✂️ 基于已有语录拆分: %d 次", split_existing)
    logger.info("   ✂️ 基于配置模式拆分: %d 次", split_pattern)
    logger.info("   📄 多行语录(已审核): %d 条", multi)
    logger.info("   📄 处理后总记录: %d 条", total)
