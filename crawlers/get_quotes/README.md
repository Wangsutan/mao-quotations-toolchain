# 人民日报语录内容补全爬虫

当 [`people_daily_quote_crawler/`](../people_daily_quote_crawler/) 初次发现文章时，部分记录的 `content` 仅为占位文本（"毛主席语录"）。本爬虫负责重新抓取这些页面，用真实的语录正文覆盖占位内容。

## 用法

```bash
# 全量更新
python -m crawlers.get_quotes

# 统计待更新记录数
python -m crawlers.get_quotes --count

# 测试单个 URL 的提取效果
python -m crawlers.get_quotes --test "https://cn.govopendata.com/renminribao/1965/10/13/1/"

# 限制处理条数（调试用）
python -m crawlers.get_quotes --limit 100
```

## 在 Python 代码中调用

```python
from get_quotes import main

# 等价于 python -m crawlers.get_quotes
main()

# 自定义参数
main(["--limit", "50"])
```

## 包结构

```
get_quotes/
├── __init__.py    — 导出 main()
├── __main__.py    — python -m 入口
├── _config.py     — Config dataclass + Record/FetchResult NamedTuple
├── _db.py         — 数据库连接、查询待更新、内容更新
├── _extractor.py  — HTML 解析：3 种提取策略 + 噪音过滤
├── _fetcher.py    — HTTP 请求 + 重试（惰性 Session 单例）
├── _batch.py      — ThreadPoolExecutor 并发编排 + 批量写库
├── _cli.py        — argparse 参数解析 + main() 分发
└── _test.py       — 单条 URL 测试（--test）
```

## 工作流程

1. 查询 `maozedong_quotes.db` 中 `content = '毛主席语录'` 且来源为 `govopendata.com` 的记录
2. 按日期排序，每 10 条一批提交到 `ThreadPoolExecutor(5)` 并发抓取
3. 每条最多重试 2 次，使用 3 种 HTML 解析策略提取正文
4. 结果批量 `UPDATE` 回数据库（线程安全）

## 输出

- 数据库 `maozedong_quotes.db` 的 `content` 字段被更新为实际语录正文
- 日志追加到 `get_quotes.log`
