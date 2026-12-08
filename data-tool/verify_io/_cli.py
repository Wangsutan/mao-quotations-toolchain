"""
命令行界面：参数解析、入口函数。
"""

import argparse
import logging
import sys
from typing import Optional

from ._config import DEFAULT_ORIG, DEFAULT_EXP, DEFAULT_COMPARE_FIELDS
from ._report import build_report

logger = logging.getLogger(__name__)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="对比原始JSON与导出JSON的差异",
    )
    parser.add_argument(
        "orig",
        nargs="?",
        default=DEFAULT_ORIG,
        help="原始JSON文件路径",
    )
    parser.add_argument(
        "exp",
        nargs="?",
        default=DEFAULT_EXP,
        help="导出JSON文件路径",
    )
    parser.add_argument(
        "-c",
        "--collections",
        action="append",
        help="只比较包含指定 collection 的语录",
    )
    parser.add_argument(
        "-e",
        "--exclude",
        action="append",
        help="排除包含指定 collection 的语录",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="将差异报告输出到文件（默认输出到终端）",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="显示更详细的差异信息",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="只显示总结信息",
    )
    parser.add_argument(
        "--show-skipped",
        action="store_true",
        help="显示被跳过的语录详细信息（默认显示前10条）",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="显示所有被跳过的语录（慎用）",
    )
    parser.add_argument(
        "--compare-fields",
        default=DEFAULT_COMPARE_FIELDS,
        help="要比较的字段，逗号分隔",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    args = _parse_args(argv or sys.argv[1:])
    report = build_report(args)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"✅ 差异报告已保存至: {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
