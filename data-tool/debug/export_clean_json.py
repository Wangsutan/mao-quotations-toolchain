#!/usr/bin/env python3
"""
从 pipeline 输出 CSV 生成干净版 JSON。
ID 使用文本哈希保证稳定：同一清洗结果始终对应同一 ID。

路径不再写死：按以下顺序解析 pipeline 项目目录
  1. --pipeline-dir 参数
  2. 环境变量 MZD_PIPELINE_DIR
  3. ~/Programming/Project/毛主席语录扩展版
  4. ~/Desktop/毛主席语录扩展版
CSV / 输出文件也可单独用 --csv / --out 指定。
"""

import argparse
import csv
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

PIPELINE_DIR_CANDIDATES = [
    Path.home() / "Programming" / "Project" / "毛主席语录扩展版",
    Path.home() / "Desktop" / "毛主席语录扩展版",
]
CSV_REL = Path("output") / "语录详细清单_合并后.csv"
DST_REL = Path("products") / "language_sentences_clean.json"


def _stable_id(text: str) -> str:
    """对清洗后的文本取 SHA256 前 8 位，作为稳定 ID。"""
    return "rmrb_" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def find_pipeline_dir(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    from_env = os.environ.get("MZD_PIPELINE_DIR")
    if from_env:
        return Path(from_env).expanduser()
    for cand in PIPELINE_DIR_CANDIDATES:
        if cand.is_dir():
            return cand
    tried = "、".join(str(c) for c in PIPELINE_DIR_CANDIDATES)
    raise SystemExit(
        f"错误：找不到「毛主席语录扩展版」项目目录（试过 {tried}）。\n"
        f"      请用 --pipeline-dir 或环境变量 MZD_PIPELINE_DIR 指定。"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="pipeline CSV → 干净版 JSON")
    parser.add_argument("--pipeline-dir", help="「毛主席语录扩展版」项目目录")
    parser.add_argument("--csv", help="输入 CSV（默认 <pipeline>/output/语录详细清单_合并后.csv）")
    parser.add_argument("--out", help="输出 JSON（默认 <pipeline>/products/language_sentences_clean.json）")
    args = parser.parse_args()

    pipeline_dir = find_pipeline_dir(args.pipeline_dir)
    csv_path = Path(args.csv).expanduser() if args.csv else pipeline_dir / CSV_REL
    dst = Path(args.out).expanduser() if args.out else pipeline_dir / DST_REL

    if not csv_path.is_file():
        raise SystemExit(f"错误：找不到 CSV {csv_path}")

    quotes_out = []
    seen = set()

    with open(csv_path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            text = row["content"].strip()
            if not text or text in seen:
                continue
            seen.add(text)
            qid = _stable_id(text)
            date_val = row.get("date", "").strip()
            created_at = date_val + "T00:00:00" if date_val else None
            quotes_out.append({
                "id": qid,
                "text": text,
                "source": "人民日报",
                "createdAt": created_at,
                "language": "zh",
                "authors": ["毛泽东"],
                "collections": ["人民日报刊载的《毛主席语录》"],
                "tags": [],
                "categories": [],
                "isStarred": False,
            })

    output = {
        "version": "1.3.0",
        "exportedAt": datetime.now().isoformat(),  # 不再写死时间戳
        "quotes": quotes_out,
    }

    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✅ 已生成: {dst}")
    print(f"  来源 CSV: {csv_path}")
    print(f"  语录数: {len(quotes_out)}")
    print(f"  ID 示例: {quotes_out[0]['id']} (哈希方式，内容不变则不变)")


if __name__ == "__main__":
    main()
