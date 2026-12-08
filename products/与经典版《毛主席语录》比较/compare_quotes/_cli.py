"""
命令行界面：参数解析、主流程、入口函数。
"""

import argparse
import logging
import os
import sys
from typing import Optional

from sentence_transformers import SentenceTransformer

from ._config import (
    DEFAULT_DB,
    DEFAULT_THRESHOLD,
    DEFAULT_REPORT,
    DEFAULT_JSON,
    DEFAULT_MODEL,
    COLLECTION_MAO,
    COLLECTION_RMRB,
)
from ._matcher import find_matches, load_quotes_by_collection
from ._output import generate_report, save_json_result

logger = logging.getLogger(__name__)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="比较「毛主席语录」与「人民日报刊载的《毛主席语录》」",
    )
    parser.add_argument("--db", default=DEFAULT_DB, help="数据库路径")
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="向量相似度阈值（默认: 0.85）",
    )
    parser.add_argument(
        "--output-report", default=DEFAULT_REPORT, help="文本报告输出路径"
    )
    parser.add_argument("--output-json", default=DEFAULT_JSON, help="JSON 结果输出路径")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="句子嵌入模型名称")
    parser.add_argument("--quiet", action="store_true", help="不显示进度条")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    args = _parse_args(argv or sys.argv[1:])

    if not os.path.exists(args.db):
        print(f"错误：数据库 {args.db} 不存在")
        sys.exit(1)

    import sqlite3

    conn = sqlite3.connect(args.db)
    try:
        mao_list = load_quotes_by_collection(conn, COLLECTION_MAO)
        rmb_list = load_quotes_by_collection(conn, COLLECTION_RMRB)

        if not mao_list:
            print(f"警告：未找到 collection '{COLLECTION_MAO}' 的语录")
        if not rmb_list:
            print(f"警告：未找到 collection '{COLLECTION_RMRB}' 的语录")

        print(
            f"加载完成：毛主席语录 {len(mao_list)} 条，人民日报刊载 {len(rmb_list)} 条"
        )
        print(f"加载模型 {args.model} ...")
        model = SentenceTransformer(args.model)

        print("开始匹配...")
        result = find_matches(mao_list, rmb_list, model, args.threshold)

        print("\n匹配结果统计：")
        print(f"精确匹配: {len(result['exact_matches'])}")
        print(f"模糊匹配 (阈值 >= {args.threshold}): {len(result['fuzzy_matches'])}")
        print(f"仅毛主席语录有: {len(result['only_mao'])}")
        print(f"仅人民日报刊载有: {len(result['only_rmb'])}")

        generate_report(result, args.output_report, args.threshold)
        save_json_result(result, args.output_json)
        print(f"\n报告已保存至: {args.output_report}")
        print(f"JSON 结果保存至: {args.output_json}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
