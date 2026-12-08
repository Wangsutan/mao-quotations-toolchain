# 《人民日报》毛主席语录爬虫

爬取 [人民日报历史档案](https://cn.govopendata.com/renminribao/) 中标题包含"毛主席语录"的文章。

## 用法

```bash
# 使用默认参数（1979年全年）
python -m crawlers.people_daily_quote_crawler

# 自定义日期范围
python -m crawlers.people_daily_quote_crawler --start 1965-01-01 --end 1966-12-31

# 自定义请求间隔
python -m crawlers.people_daily_quote_crawler --interval 2
```

## 在 Python 代码中调用

```python
from people_daily_quote_crawler import run_crawler

run_crawler("1965-01-01", "1966-12-31")
```

## 包结构

```
people_daily_quote_crawler/
├── __init__.py    — 导出 run_crawler() 和 main()
├── __main__.py    — python -m 入口
├── _config.py     — Config dataclass（时间范围/关键词/请求参数）
├── _db.py         — 数据库初始化与存储
├── _fetcher.py    — HTTP 请求与指数退避重试
├── _parser.py     — HTML 解析（关键词搜索、正文提取）
├── _crawler.py    — PeopleDailyCrawler 编排层
└── _cli.py        — 命令行参数解析
```

> 依赖：日期列表页 → 全部文章标题的解析已独立到 [`crawlers/people_daily_titles`](../people_daily_titles/)（无关键词过滤），本爬虫只负责在自身环节按关键词筛选。

## 模块职责

| 模块 | 职责 | 行数 |
|------|------|------|
| `_fetcher.py` | GET 请求 + 指数退避重试（惰性 Session 单例） | 65 |
| `_parser.py`  | 纯函数式的 HTML 解析：关键词匹配、正文提取 | 79 |
| `_crawler.py` | `PeopleDailyCrawler` 编排：调用 people_daily_titles 取标题 → 关键词过滤 → 正文提取 → 入库 | 145 |
| `_db.py`      | 幂等插入 + 唯一性去重 | 62 |
| `_config.py`  | `Config` dataclass，所有参数集中管理 | 55 |
| `_cli.py`     | argparse 参数解析 + 日志初始化 | 58 |

## 输出

文章存入项目根目录的 `maozedong_quotes.db`（与 `get_quotes/` 共用同一数据库），日志追加到 `get_quotes.log`。
