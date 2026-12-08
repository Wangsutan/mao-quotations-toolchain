"""
输出：文本报告 + JSON 结果。
"""

import json
import logging

from ._config import DEFAULT_REPORT, DEFAULT_JSON

logger = logging.getLogger(__name__)


def generate_report(
    result: dict, output_file: str = DEFAULT_REPORT, threshold: float = 0.85
) -> None:
    """生成人类可读的文本比对报告。"""
    fuzzy_sorted = sorted(result["fuzzy_matches"], key=lambda x: x[4], reverse=True)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write("毛主席语录 vs 人民日报刊载《毛主席语录》 比较报告\n")
        f.write("=" * 80 + "\n\n")

        f.write("【统计】\n")
        f.write(f"毛主席语录总数: {result['total_mao']}\n")
        f.write(f"人民日报刊载总数: {result['total_rmb']}\n")
        f.write(f"精确匹配数量: {len(result['exact_matches'])}\n")
        f.write(f"模糊匹配数量 (阈值 >= {threshold}): {len(result['fuzzy_matches'])}\n")
        f.write(f"仅毛主席语录有: {len(result['only_mao'])}\n")
        f.write(f"仅人民日报刊载有: {len(result['only_rmb'])}\n\n")

        _write_section(f, "精确匹配", result["exact_matches"])
        _write_section(
            f,
            "模糊匹配（按相似度从高到低排列）",
            [(m[0], m[1], f"相似度: {m[4]:.4f}", m[2], m[3]) for m in fuzzy_sorted],
        )
        _write_section(f, "仅毛主席语录有", result["only_mao"])
        _write_section(f, "仅人民日报刊载有", result["only_rmb"])

        f.write("=" * 80 + "\n")
        f.write("报告结束\n")


def _write_section(f, title: str, items: list) -> None:
    """写一个报告章节。"""
    f.write("-" * 80 + "\n")
    f.write(f"【{title}】\n")
    for entry in items:
        if len(entry) == 4:
            mao_id, rmb_id, mao_text, rmb_text = entry
            f.write(f"毛主席ID: {mao_id}\n人民日报ID: {rmb_id}\n文本: {mao_text}\n\n")
        elif len(entry) == 5:
            mao_id, rmb_id, extra, mao_text, rmb_text = entry
            f.write(f"毛主席ID: {mao_id}\n人民日报ID: {rmb_id}\n{extra}\n")
            f.write(f"毛主席文本: {mao_text}\n人民日报文本: {rmb_text}\n\n")
        elif len(entry) == 2:
            idx, text = entry
            f.write(f"ID: {idx}\n文本: {text}\n\n")


def save_json_result(result: dict, output_file: str = DEFAULT_JSON) -> None:
    """保存为结构化 JSON 结果。"""
    fuzzy_sorted = sorted(result["fuzzy_matches"], key=lambda x: x[4], reverse=True)

    data = {
        "total_mao": result["total_mao"],
        "total_rmb": result["total_rmb"],
        "exact_matches": [list(m) for m in result["exact_matches"]],
        "fuzzy_matches": [list(m) for m in fuzzy_sorted],
        "only_mao": [list(m) for m in result["only_mao"]],
        "only_rmb": [list(m) for m in result["only_rmb"]],
    }
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
