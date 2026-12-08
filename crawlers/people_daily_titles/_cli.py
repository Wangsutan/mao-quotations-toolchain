# -*- coding: utf-8 -*-

"""
命令行界面：按日抓取《人民日报》全部文章标题。

输出方式由用户选择（``--output``）：
    print — 打印到 stdout（可管道/重定向，流通给下一个处理环节）
    db    — 持久化到独立的 SQLite 数据库（默认 people_daily_titles.db）
    both  — 两者都要

日志写入独立的 ``people_daily_titles.log`` 与 stderr，stdout 只输出标题数据，
便于直接接入下游流水线。
"""

import argparse
import json
import logging
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

from ._config import ArticleTitle, CFG
from ._core import iter_day_titles
from ._db import count_titles, fetch_titles, init_db, save_titles
from ._stats import collect_stats, load_theme_patterns
from ._test import run_test

_LOG_FILE = Path(__file__).resolve().parent.parent.parent / "people_daily_titles.log"

# ── 日志：文件 + stderr（stdout 保持纯净，只输出标题数据） ─────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stderr),
    ],
)
logger = logging.getLogger(__name__)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="获取某日《人民日报》列表页中的全部文章标题（独立功能，无关键词过滤）",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--date",
        metavar="YYYY-MM-DD",
        help="抓取单日（与 --start/--end 二选一）",
    )
    group.add_argument(
        "--start",
        metavar="YYYY-MM-DD",
        help="起始日期（与 --end 搭配抓取区间）",
    )
    parser.add_argument(
        "--end",
        metavar="YYYY-MM-DD",
        default=None,
        help="截止日期（默认同 --start）",
    )
    parser.add_argument(
        "--output",
        choices=("print", "db", "both"),
        default="print",
        help="输出方式: print=打印到 stdout, db=写入独立数据库, both=两者都要 (默认: %(default)s)",
    )
    parser.add_argument(
        "--db",
        metavar="PATH",
        default=None,
        help="独立数据库路径（默认: %s）" % CFG.db_path,
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print 输出使用 JSON Lines 格式（每行一条标题）",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=CFG.request_interval,
        metavar="SECONDS",
        help="相邻两日之间的请求间隔秒数 (默认: %(default)s)",
    )
    parser.add_argument(
        "--test",
        nargs="?",
        const=True,
        default=False,
        metavar="YYYY-MM-DD",
        help="冒烟测试：抓取单日并打印统计（可指定日期，默认今天）",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="统计模式：为标题库中的文章抓版面页、按锚点提取正文并统计字数，存入 article_stats 表",
    )
    parser.add_argument(
        "--theme",
        metavar="PATH",
        default=None,
        help="主题关键词 TOML（如 keywords/education.toml）；仅统计标题命中任一关键词的文章；缺省统计全部",
    )
    return parser.parse_args(argv)


def _resolve_range(args: argparse.Namespace) -> tuple[str, str]:
    """确定日期区间：--date 为单日，--start/--end 为区间。"""
    if args.date:
        return args.date, args.date
    if args.start:
        return args.start, args.end or args.start
    raise SystemExit("请指定 --date 或 --start（例如 --date 1965-01-01）")


def _print_day(date_str: str, titles: list[ArticleTitle], as_json: bool) -> None:
    """把一天的标题打印到 stdout。"""
    if as_json:
        for t in titles:
            print(json.dumps(asdict(t), ensure_ascii=False))
        return

    print(f"== {date_str} == 共 {len(titles)} 篇")
    for t in titles:
        print(f"[{t.edition}] {t.title}")
        print(f"    {t.url}")


def _run_stats(args: argparse.Namespace) -> None:
    """统计模式：版面 + 字数。"""
    db_path = Path(args.db) if args.db else CFG.db_path

    if args.date or args.start:
        start_date, end_date = _resolve_range(args)
        titles = fetch_titles(db_path, start_date, end_date)
        logger.info("统计区间: %s 至 %s", start_date, end_date)
    else:
        titles = fetch_titles(db_path)
        logger.info("统计区间: 全部")

    if args.theme:
        patterns = load_theme_patterns(Path(args.theme))
        titles = [t for t in titles if any(p in t.title for p in patterns)]
        logger.info(
            "主题过滤: %s（%d 个关键词）→ %d 篇文章",
            args.theme,
            len(patterns),
            len(titles),
        )
    else:
        logger.info("无主题过滤，统计全部 %d 篇文章", len(titles))

    if not titles:
        logger.warning("没有需要统计的文章")
        return

    CFG.request_interval = args.interval
    result = collect_stats(titles, db_path, args.interval)

    summary = (
        f"统计完成: 请求 {result.requested} 篇 / 成功 {result.done} / "
        f"无正文 {result.no_text} / 版面失败 {result.failed_editions} / "
        f"已存在跳过 {result.skipped} -> {db_path}"
    )
    logger.info(summary)
    print(summary)


def main(argv: Optional[list[str]] = None) -> None:
    """主入口。"""
    logger.info("=" * 80)
    logger.info("程序启动: %s", datetime.now())

    args = _parse_args(argv or sys.argv[1:])

    if args.test is not False:
        test_date: Optional[str] = args.test if isinstance(args.test, str) else None
        run_test(test_date)
        return

    if args.stats:
        _run_stats(args)
        logger.info("程序结束: %s", datetime.now())
        return

    start_date, end_date = _resolve_range(args)
    CFG.request_interval = args.interval
    db_path = Path(args.db) if args.db else CFG.db_path

    wants_db = args.output in ("db", "both")
    wants_print = args.output in ("print", "both")
    if wants_db:
        init_db(db_path)

    logger.info("抓取区间: %s 至 %s", start_date, end_date)
    logger.info("输出方式: %s", args.output)

    total_days = 0
    total_titles = 0
    failed_days = 0
    total_inserted = 0

    for date_str, titles in iter_day_titles(start_date, end_date):
        total_days += 1
        if titles is None:
            failed_days += 1
            continue

        total_titles += len(titles)

        if wants_db:
            stats = save_titles(titles, db_path)
            total_inserted += stats.inserted

        if wants_print:
            _print_day(date_str, titles, args.json)

    # ── 汇总 ──
    summary = (
        f"完成: 共 {total_days} 天, 获取到 {total_titles} 篇标题, 失败 {failed_days} 天"
    )
    if wants_db:
        summary += (
            f", 本次新增入库 {total_inserted} 条, "
            f"库内累计 {count_titles(db_path)} 条 ({db_path})"
        )
    logger.info(summary)
    if wants_print and not args.json:
        print(summary)
    logger.info("程序结束: %s", datetime.now())


if __name__ == "__main__":
    main()
