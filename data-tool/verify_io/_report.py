"""
报告生成：执行对比并渲染文本报告。
"""

import json
import argparse
import logging
import sys

from ._compare import (
    compare_associations,
    compare_quotes,
    filter_quotes_by_collections,
    load_json,
)

logger = logging.getLogger(__name__)


def _emit(lines: list[str], text: str = "") -> None:
    """收集输出行。"""
    lines.append(text)


def build_report(args: argparse.Namespace) -> str:
    """执行对比并构建报告文本。"""
    # ── 加载 ──
    try:
        orig = load_json(args.orig)
        exp = load_json(args.exp)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logger.error("文件加载失败: %s", e)
        sys.exit(1)

    orig_quotes = orig.get("quotes", [])
    exp_quotes = exp.get("quotes", [])

    orig_filtered = filter_quotes_by_collections(
        orig_quotes,
        args.collections,
        args.exclude,
    )
    exp_filtered = filter_quotes_by_collections(
        exp_quotes,
        args.collections,
        args.exclude,
    )

    compare_fields = [f.strip() for f in args.compare_fields.split(",")]

    (
        stats,
        field_diffs,
        complete_diff_ids,
        skipped_details,
        only_orig_ids,
        only_exp_ids,
    ) = compare_quotes(
        orig_filtered,
        exp_filtered,
        compare_fields,
        verbose=args.verbose,
        show_skipped=args.show_skipped,
        full_skipped=args.full,
    )

    # ── 构建输出 ──
    out: list[str] = []
    _emit(out, f"原始文件: {args.orig}")
    _emit(out, f"导出文件: {args.exp}")
    if args.collections:
        _emit(out, f"过滤: 只包含 collections 中的 {args.collections}")
    if args.exclude:
        _emit(out, f"排除: 排除 collections 中的 {args.exclude}")
    _emit(out, "=" * 60)

    if not args.quiet:
        _emit(out, "📊 语录对比:")
        _emit(out, f"  原始语录数: {stats['total_orig']}")
        _emit(out, f"  导出语录数: {stats['total_exp']}")
        _emit(out, f"  共同ID数: {stats['common']}")
        _emit(out, f"  仅在原始中存在（被跳过）: {stats['only_orig']}")
        _emit(out, f"  仅在导出中存在: {stats['only_exp']}")

        if stats["only_orig"] > 0 and (args.show_skipped or args.verbose or args.full):
            _emit(out, "\n被跳过的语录示例:")
            for i, d in enumerate(skipped_details):
                _emit(
                    out,
                    f"  {i + 1}. ID: {d['id'][:8]}... "
                    f"collections: {d['collections']}, 文本: {d['text_preview']}",
                )
        _emit(out, "")

        if field_diffs:
            _emit(out, "⚠️ 字段不一致的语录ID（按字段）:")
            for field, ids in field_diffs.items():
                _emit(out, f"  {field}: {len(ids)} 条")
            if args.verbose:
                for field, ids in field_diffs.items():
                    _emit(out, f"\n  字段 '{field}' 差异详情（前5条）:")
                    source = {q["id"]: q for q in orig_filtered}
                    exp_map = {q["id"]: q for q in exp_filtered}
                    for qid in ids[:5]:
                        o = source.get(qid, {})
                        exp_item = exp_map.get(qid, {})
                        _emit(
                            out,
                            f"    ID {qid[:8]}: "
                            f"原始={repr(o.get(field))}, "
                            f"导出={repr(exp_item.get(field))}",
                        )
        else:
            _emit(out, "✅ 所有共同ID的字段完全一致")
        _emit(out, "")

        # 关联数据对比
        for key, fields in [
            (
                "translations",
                ["text", "language", "isDefault", "createdAt", "updatedAt"],
            ),
            ("vocabulary", ["word", "createdAt", "isStarred"]),
            ("notes", ["text", "createdAt", "updatedAt"]),
        ]:
            res, *_ = compare_associations(
                orig,
                exp,
                key,
                "quoteId",
                fields,
                verbose=args.verbose,
            )
            _emit(out, f"{key}:")
            _emit(out, f"  原始: {res['total_orig']}, 导出: {res['total_exp']}")
            _emit(
                out,
                f"  仅原始关联: {res['only_orig_quote']}, "
                f"仅导出关联: {res['only_exp_quote']}",
            )
            _emit(
                out,
                f"  共同条目: {res['common_items']}, "
                f"字段差异: {'⚠️ ' + str(res['field_diff']) if res['field_diff'] else '✅ 无'}",
            )
            _emit(out, "")

        _emit(out, "=" * 60)
        _emit(out, "总结:")
        _emit(out, f"  原始（过滤后）: {stats['total_orig']} 条")
        _emit(out, f"  导出（过滤后）: {stats['total_exp']} 条")
        _emit(out, f"  被跳过: {stats['only_orig']} 条")
        _emit(out, f"  字段一致性: {'✅' if not field_diffs else '⚠️ 有差异'}")
        if only_exp_ids:
            _emit(out, f"  警告: 导出中有 {len(only_exp_ids)} 个ID在原始中找不到")
    else:
        _emit(
            out,
            f"总语录: 原始 {stats['total_orig']}, 导出 {stats['total_exp']}, "
            f"共同 {stats['common']}, 跳过 {stats['only_orig']}, "
            f"字段差异 {len(field_diffs)} 个字段",
        )

    return "\n".join(out)
