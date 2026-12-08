# -*- coding: utf-8 -*-
"""
命令行：`python -m clean_punct`。

默认是**演练**（dry-run）：只报告会改什么，不写库。要真改必须显式 `--apply`，
且写库前自动备份。
"""

import argparse
import datetime as dt
import logging
import shutil
import sqlite3
import sys
from pathlib import Path

from ._rules import HALFWIDTH_MAP, KEEP_AS_IS, context_of, normalize, scan

logger = logging.getLogger(__name__)

DEFAULT_DB = str(Path.home() / "Desktop" / "语录数据工具" / "data" / "classic_quotes.db")
DEFAULT_COLUMNS = ("text", "source")


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="python -m clean_punct",
        description="把中文语录里混入的半角字符规范成全角（数据侧根治「字格」问题）",
    )
    p.add_argument("--db", default=DEFAULT_DB, help=f"数据库路径（默认 {DEFAULT_DB}）")
    p.add_argument(
        "--columns",
        default=",".join(DEFAULT_COLUMNS),
        help=f"要清洗的列，逗号分隔（默认 {','.join(DEFAULT_COLUMNS)}）",
    )
    p.add_argument("--apply", action="store_true", help="真的写库（默认只演练）")
    p.add_argument(
        "--check",
        action="store_true",
        help="只检查：发现该改的字符就以退出码 1 结束（给标准作业流程当验收步骤用）",
    )
    p.add_argument("--no-backup", action="store_true", help="写库前不备份（默认会备份）")
    p.add_argument("--report", help="把逐条改动写到文件（Markdown 表格）")
    p.add_argument("--limit", type=int, default=200, help="终端最多打印多少条改动（默认 200）")
    p.add_argument("-v", "--verbose", action="store_true", help="打印每个规则字符的说明")
    return p.parse_args(argv)


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    db = Path(args.db)
    if not db.exists():
        logger.error("✗ 找不到数据库：%s", db)
        return 2

    columns = [c.strip() for c in args.columns.split(",") if c.strip()]
    conn = sqlite3.connect(db)
    cols = _table_columns(conn, "quotes")
    unknown = [c for c in columns if c not in cols]
    if unknown:
        logger.error("✗ quotes 表里没有这些列：%s（现有：%s）", unknown, sorted(cols))
        return 2

    # ── 扫描 ───────────────────────────────────────────
    edits: list[tuple[str, str, int, str, str, str]] = []  # (id, 列, 位置, 旧, 新, 上下文)
    per_char: dict[str, int] = {}
    touched_rows: set[tuple[str, str]] = set()
    new_values: dict[tuple[str, str], str] = {}

    for col in columns:
        rows = list(conn.execute(f"SELECT id, {col} FROM quotes WHERE {col} IS NOT NULL AND {col} <> ''"))
        for rid, value in rows:
            hits = scan(value)
            if not hits:
                continue
            touched_rows.add((rid, col))
            new_values[(rid, col)] = normalize(value)
            for i, old, new in hits:
                edits.append((rid, col, i, old, new, context_of(value, i)))
                per_char[f"{old}→{new}"] = per_char.get(f"{old}→{new}", 0) + 1

    print("═" * 72)
    print("中文语料半角字符清洗" + ("（演练，不写库）" if not args.apply else "（--apply，将写库）"))
    print(f"库：{db}")
    print(f"列：{', '.join(columns)}")
    print("═" * 72)

    if args.verbose:
        print("\n规则（只在中文语境里生效，判据见 _rules.py）：")
        for old, new in sorted(HALFWIDTH_MAP.items()):
            print(f"  {old!r} → {new!r}")
        print("  保持原样：" + " ".join(repr(c) for c in sorted(KEEP_AS_IS)))

    if not edits:
        print("\n✓ 没有需要改的字符 —— 数据已经是全角字格（这一步可重复执行）")
        return 0

    print(f"\n命中 {len(edits)} 个字符，分布在 {len(touched_rows)} 行（行 × 列）：")
    for k, v in sorted(per_char.items(), key=lambda x: -x[1]):
        print(f"  {k}  ×{v}")

    print(f"\n逐条改动（最多显示 {args.limit} 条）：")
    for rid, col, i, old, new, ctx in edits[: args.limit]:
        print(f"  [{col}] {rid}  第 {i} 字  {old!r} → {new!r}   …{ctx}…")
    if len(edits) > args.limit:
        print(f"  …另有 {len(edits) - args.limit} 条，见 --report 输出")

    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        with rp.open("w", encoding="utf-8") as f:
            f.write(f"# 半角字符清洗报告\n\n库：`{db}`\n\n共 {len(edits)} 个字符，{len(touched_rows)} 行。\n\n")
            f.write("| 列 | id | 位置 | 原 | 新 | 上下文 |\n|---|---|---|---|---|---|\n")
            for rid, col, i, old, new, ctx in edits:
                f.write(f"| {col} | {rid} | {i} | `{old}` | `{new}` | {ctx} |\n")
        print(f"\n报告已写出：{rp}")

    if args.check:
        print("\n✗ --check：数据里仍有需要规范的半角字符")
        return 1

    if not args.apply:
        print("\n（演练结束。要真正改写请加 --apply；写库前会自动备份）")
        return 0

    # ── 写库 ───────────────────────────────────────────
    if not args.no_backup:
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = db.with_name(f"{db.name}.bak-{stamp}")
        shutil.copy2(db, backup)
        print(f"\n已备份：{backup}")

    with conn:
        for (rid, col), value in new_values.items():
            conn.execute(f"UPDATE quotes SET {col} = ? WHERE id = ?", (value, rid))
    conn.close()
    print(f"✓ 已改写 {len(touched_rows)} 行 / {len(edits)} 个字符")
    print("\n接着按标准作业流程做：")
    print("  1) python -m clean_punct --check        # 应当 0 命中")
    print("  2) python -m db_io --mode export        # 刷新给 APP 的导出")
    print("  3) 同步下游快照：products/与经典版《毛主席语录》比较/data/classic_quotes.db")
    print("  4) 重导 mao-banner 的 quotes.json → 重新构建部署")
    return 0
