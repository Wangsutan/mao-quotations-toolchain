"""
对比逻辑：语录对比、关联数据对比、collection 过滤。
"""

import json
from collections import defaultdict
from typing import Optional


def load_json(path: str) -> dict:
    """加载 JSON 文件。"""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def filter_quotes_by_collections(
    quotes: list[dict],
    include_list: Optional[list[str]] = None,
    exclude_list: Optional[list[str]] = None,
) -> list[dict]:
    """
    根据 collection 名称过滤语录列表。

    Parameters
    ----------
    quotes       : 完整语录列表。
    include_list : 若指定，只保留 collections 中含任一名称的条目。
    exclude_list : 若指定，排除 collections 中含任一名称的条目。
    """
    if include_list is None and exclude_list is None:
        return quotes
    result = []
    for q in quotes:
        cols = q.get("collections", [])
        if include_list and not any(c in cols for c in include_list):
            continue
        if exclude_list and any(c in cols for c in exclude_list):
            continue
        result.append(q)
    return result


def compare_quotes(
    original: list[dict],
    exported: list[dict],
    compare_fields: list[str],
    verbose: bool = False,
    show_skipped: bool = False,
    full_skipped: bool = False,
) -> tuple:
    """
    对比两份语录数据，返回详细差异。

    比较策略：按 ID 匹配后逐字段对比。
    不同类型字段用不同比较方式（布尔、排序列表、字符串）。
    """
    orig_by_id = {q["id"]: q for q in original}
    exp_by_id = {q["id"]: q for q in exported}

    orig_ids = set(orig_by_id.keys())
    exp_ids = set(exp_by_id.keys())

    only_orig = orig_ids - exp_ids
    only_exp = exp_ids - orig_ids
    common = orig_ids & exp_ids

    stats = {
        "total_orig": len(orig_ids),
        "total_exp": len(exp_ids),
        "common": len(common),
        "only_orig": len(only_orig),
        "only_exp": len(only_exp),
    }

    field_diffs: dict = defaultdict(list)
    complete_diff_ids: list[str] = []

    for qid in common:
        o = orig_by_id[qid]
        e = exp_by_id[qid]
        diff_fields = []
        for field in compare_fields:
            if field == "isStarred":
                o_val = o.get(field, False)
                e_val = e.get(field, False)
            elif field in ("authors", "collections", "categories", "tags"):
                o_val = sorted(o.get(field, []))
                e_val = sorted(e.get(field, []))
            else:
                o_val = o.get(field, "")
                e_val = e.get(field, "")
            if o_val != e_val:
                diff_fields.append(field)
        if diff_fields:
            complete_diff_ids.append(qid)
            for f in diff_fields:
                field_diffs[f].append(qid)

    skipped_details: list[dict] = []
    if only_orig and (show_skipped or verbose or full_skipped):
        limit = None if (full_skipped or show_skipped) else 10
        for i, qid in enumerate(list(only_orig)):
            if limit is not None and i >= limit:
                break
            q = orig_by_id[qid]
            skipped_details.append(
                {
                    "id": qid,
                    "collections": q.get("collections"),
                    "text_preview": (q.get("text", "")[:50] + "...")
                    if len(q.get("text", "")) > 50
                    else q.get("text", ""),
                    "source": q.get("source", ""),
                }
            )

    return stats, field_diffs, complete_diff_ids, skipped_details, only_orig, only_exp


def compare_associations(
    orig_data: dict,
    exp_data: dict,
    key: str,
    id_field: str,
    fields_to_compare: list[str],
    verbose: bool = False,
) -> tuple:
    """
    对比关联数据（翻译、词汇、笔记）。

    检查维度：
    - 按 quote_id 分组，看哪些引文有关联数据
    - 按条目 ID 对比，看哪些新增/删除/字段变化
    """
    orig_list = orig_data.get(key, [])
    exp_list = exp_data.get(key, [])

    orig_by_quote: dict = defaultdict(list)
    for item in orig_list:
        orig_by_quote[item.get("quoteId")].append(item)
    exp_by_quote: dict = defaultdict(list)
    for item in exp_list:
        exp_by_quote[item.get("quoteId")].append(item)

    only_orig_quote = set(orig_by_quote.keys()) - set(exp_by_quote.keys())
    only_exp_quote = set(exp_by_quote.keys()) - set(orig_by_quote.keys())

    orig_item_ids = {item["id"] for item in orig_list}
    exp_item_ids = {item["id"] for item in exp_list}
    only_orig_items = orig_item_ids - exp_item_ids
    only_exp_items = exp_item_ids - orig_item_ids
    common_items = orig_item_ids & exp_item_ids

    field_diff: dict = defaultdict(list)
    if common_items:
        orig_by_item = {item["id"]: item for item in orig_list}
        exp_by_item = {item["id"]: item for item in exp_list}
        for item_id in common_items:
            o = orig_by_item[item_id]
            e = exp_by_item[item_id]
            diff_fields = []
            for field in fields_to_compare:
                o_val = o.get(field)
                e_val = e.get(field)
                if field in ("isDefault", "isStarred"):
                    o_val = bool(o_val)
                    e_val = bool(e_val)
                if o_val != e_val:
                    diff_fields.append(field)
            if diff_fields:
                for f in diff_fields:
                    field_diff[f].append(item_id)

    result = {
        "total_orig": len(orig_list),
        "total_exp": len(exp_list),
        "only_orig_quote": len(only_orig_quote),
        "only_exp_quote": len(only_exp_quote),
        "only_orig_items": len(only_orig_items),
        "only_exp_items": len(only_exp_items),
        "common_items": len(common_items),
        "field_diff": dict(field_diff),
    }
    return result, only_orig_items, only_exp_items
