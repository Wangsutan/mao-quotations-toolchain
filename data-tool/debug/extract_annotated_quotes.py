#!/usr/bin/env python3
"""
从 language_sentences_backup_*.json 中按 notes 标注筛选条目。

筛选策略通过两个列表统一管理：
  SKIP    — 已确认处理完毕，不显示的标注类型
  KEEP    — 仍需人工审核的标注类型（默认展示全部，由 SKIP 排除）
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

DEFAULT_JSON = Path(__file__).parent / "language_sentences_backup_20260728_1251.json"

# ──────────────────────────────────────────────
# 筛选策略（统一管理）
#   SKIP: 已确认处理完毕，不显示
#   KEEP: 仍需审核的（默认全部展示，SKIP 之外的自动归入 KEEP）
# ──────────────────────────────────────────────
SKIP: set[str] = {
    "来源",           # pipeline 自动清理尾部《…》
    "引用",           # pipeline 自动清理尾部来源
    "疑问",           # 已逐条确认
    "疑问？",         # 已确认
    "问题",           # 已修复
    "什么时候说的",   # 不再处理
    "名句！",         # 不再处理
    "引号",           # 已统一为双引号
    "拆分",           # 已由 pipeline 拆分
    "拆分？",         # 已确认无需拆分
}

# ── 自动推导需要显示的标注类型 ──
KEEP: set[str] = set()  # 运行时从实际标注中减去 SKIP


def main():
    if len(sys.argv) >= 2:
        path = Path(sys.argv[1])
    else:
        path = DEFAULT_JSON

    if not path.exists():
        print(f"文件不存在: {path}")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    quotes = {q["id"]: q for q in data.get("quotes", [])}
    notes = data.get("notes", [])

    if not notes:
        print("(无 notes 数据)")
        return

    # 按标注类型分组
    by_type: dict[str, list] = defaultdict(list)
    missing: list = []

    for n in notes:
        label = n["text"].strip()
        qid = n["quoteId"]
        if qid in quotes:
            by_type[label].append((n, quotes[qid]))
        else:
            missing.append((n, qid))

    # 输出
    all_labels = sorted(by_type.keys())
    show_labels = [l for l in all_labels if l not in SKIP]

    for label in show_labels:
        items = by_type[label]
        print(f"{'=' * 60}")
        print(f"▶ {label}  (共 {len(items)} 条)")
        print(f"{'=' * 60}")
        print()

        for i, (note, quote) in enumerate(items, 1):
            text = quote.get("text", "")
            source = quote.get("source", "")
            date = quote.get("createdAt", "")
            authors = ", ".join(quote.get("authors", []))
            collections = ", ".join(quote.get("collections", []))
            categories = ", ".join(quote.get("categories", []))

            print(f"  ── [{i}/{len(items)}] ──")
            print(f"  ID:       {note['quoteId']}")
            print(f"  作者:     {authors}")
            print(f"  来源:     {source}")
            print(f"  日期:     {date}")
            print(f"  合集:     {collections}")
            print(f"  分类:     {categories}")
            print(f"  文本:")
            for line in text.split("\n"):
                print(f"    {line}")
            print()

    # 报告缺失的
    if missing:
        print(f"{'=' * 60}")
        print(f"⚠ 找不到对应语录的 notes ({len(missing)} 条)")
        print(f"{'=' * 60}")
        for n, qid in missing:
            print(f"  note={n['text']} | quoteId={qid}")
        print()

    # 汇总
    print(f"{'=' * 60}")
    print(f"📊 汇总")
    print(f"{'=' * 60}")
    for label in all_labels:
        if label in SKIP:
            print(f"  ⏭ {label}: {len(by_type[label])} 条（已跳过）")
        else:
            print(f"  ▶ {label}: {len(by_type[label])} 条")
    if missing:
        print(f"  ⚠ 找不到语录: {len(missing)} 条")
    total_show = sum(len(by_type.get(l, [])) for l in show_labels)
    total_all = len(notes)
    print(f"  ──────")
    print(f"  显示 {total_show} / 共 {total_all} 条")


if __name__ == "__main__":
    main()
