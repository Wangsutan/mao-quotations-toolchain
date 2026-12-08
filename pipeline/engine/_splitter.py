"""
语录拆分模块：按配置模式拆分、按已有索引匹配拆分、混合拆分策略。
"""

import logging
import re

import pandas as pd

from ._cleaner import is_standalone_quote
from ._config import load_config as _load_split_config

logger = logging.getLogger(__name__)


def apply_merge(text: str, merge_patterns: list[dict[str, str]]) -> str:
    """
    应用合并规则：将符合模式的连续行合并为一条语录。

    Returns
    -------
    合并后的文本，若无匹配则返回原文本。
    """
    for pattern_info in merge_patterns:
        pattern = pattern_info.get("pattern", "")
        target = pattern_info.get("target", "")
        if not pattern or not target:
            continue

        if re.search(pattern, text, re.DOTALL):
            return target

    return text


def split_by_pattern(text: str, split_patterns: list[str]) -> tuple[bool, list[str]]:
    """
    按配置的拆分模式将文本拆分为多条语录。

    支持两种场景：
    1. 多行文本（含 \\n）：按换行符拆分行，每行一条。
    2. 单行拼接文本（无 \\n）：通过拆分模式标注边界，在边界处插入 \\n 再拆分。

    Returns
    -------
    ``(是否拆分成功, 拆分后的行列表)``。
    """
    # ── Pass 1: 多行文本，按 \\n 拆分（原有逻辑）──
    if "\n" in text:
        for pattern in split_patterns:
            if re.search(pattern, text, re.DOTALL):
                lines = [line.strip() for line in text.split("\n") if line.strip()]
                if len(lines) >= 2:
                    valid_lines = [ln for ln in lines if len(ln) >= 5]
                    if len(valid_lines) >= 2:
                        return True, valid_lines

    # ── Pass 2: 单行拼接文本，按拆分模式边界切割──
    if "\n" not in text and len(text) >= 10:
        # 收集所有非重叠的模式匹配区间
        # 同时使用 split_patterns 和 standalone_patterns（去掉 ^$ 锚）
        matches: list[tuple[int, int]] = []
        for pattern in split_patterns:
            for m in re.finditer(pattern, text):
                s, e = m.start(), m.end()
                if e - s >= 3:
                    matches.append((s, e))
        _split_cfg = _load_split_config()
        standalone = _split_cfg.get("standalone_patterns", [])
        for pattern in standalone:
            subpat = pattern
            if subpat.startswith("^"):
                subpat = subpat[1:]
            if subpat.endswith("$"):
                subpat = subpat[:-1]
            for m in re.finditer(subpat, text):
                s, e = m.start(), m.end()
                if e - s >= 3:
                    matches.append((s, e))

        if matches:
            # 按位置排序，合并真正重叠的区间（相邻边界不合并）
            matches.sort()
            merged: list[tuple[int, int]] = [matches[0]]
            for s, e in matches[1:]:
                if s < merged[-1][1]:  # 严格重叠才合并，相邻不合并
                    merged[-1] = (merged[-1][0], max(merged[-1][1], e))
                else:
                    merged.append((s, e))

            # 构建所有可能的分段候选
            # 只有匹配模式的文本才作为独立段，间隙/尾部不再自动补入
            # （避免「全心全意」等既是独立口号又是长句开头时被误拆）
            segments: list[str] = []
            for s, e in merged:
                seg = text[s:e].strip()
                if seg and len(seg) >= 2:
                    segments.append(seg)

            if len(segments) >= 2:
                return True, segments

    return False, []


def split_by_existing_quotes(
    text: str, quote_set: set[str]
) -> tuple[bool, list[str], str]:
    """
    基于已有的单条语录索引匹配拆分多行文本。

    Returns
    -------
    ``(是否拆分成功, 拆分后的行列表, 匹配方法描述)``。
    """
    if not text or "\n" not in text or not quote_set:
        return False, [], ""

    lines = [line.strip() for line in text.split("\n") if line.strip()]
    valid_lines = [ln for ln in lines if len(ln) >= 5]
    if len(valid_lines) < 2:
        return False, [], ""

    matched_lines: list[str] = []
    matched_count = 0

    for line in valid_lines:
        if line in quote_set:
            matched_lines.append(line)
            matched_count += 1
        else:
            normalized = line.rstrip("。，、；：！？.")
            if normalized in quote_set:
                matched_lines.append(normalized)
                matched_count += 1
            else:
                for q in quote_set:
                    if len(q) >= 10 and q in line:
                        matched_lines.append(q)
                        matched_count += 1
                        break

    if matched_count >= 2:
        return True, matched_lines, f"匹配了 {matched_count} 条已有语录"

    return False, [], ""


def split_by_hybrid(
    text: str,
    merge_patterns: list[dict[str, str]],
    split_patterns: list[str],
    quote_set: set[str],
    standalone_patterns: list[str],
) -> tuple[bool, list[str], str]:
    """
    混合拆分策略（按优先级尝试）：

    1. 如果所有行都是独立语录，直接拆分
    2. 基于已有语录索引匹配拆分
    3. 使用配置的拆分模式匹配
    """
    # 第一步：判断是否所有行都是独立语录
    if "\n" in text:
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        valid_lines = [ln for ln in lines if len(ln) >= 2]
        if valid_lines and all(
            is_standalone_quote(line, standalone_patterns) for line in valid_lines
        ):
            return True, valid_lines, "每行都是独立语录"

    # 第二步：基于已有语录匹配
    success, result_lines, method = split_by_existing_quotes(text, quote_set)
    if success:
        return True, result_lines, method

    # 第三步：配置模式匹配
    success, result_lines = split_by_pattern(text, split_patterns)
    if success:
        return True, result_lines, "配置模式匹配"

    return False, [], ""


def build_existing_quote_index(df_initial: pd.DataFrame) -> set[str]:
    """
    从已处理的单条语录 DataFrame 中构建去重索引。

    Returns
    -------
    语录内容集合（用于匹配拆分）。
    """
    if df_initial is None or df_initial.empty:
        return set()

    single_quotes: set[str] = set()
    for _, row in df_initial.iterrows():
        content: str = row.get("content", "")
        if content and len(content) >= 3:
            single_quotes.add(content)

    logger.info("📚 从已有数据中提取了 %d 条单条语录作为匹配库", len(single_quotes))
    return single_quotes
