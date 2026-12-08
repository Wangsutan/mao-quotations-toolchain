# people_daily_titles — 《人民日报》每日全部文章标题提取（独立功能）

从 [人民日报历史档案](https://cn.govopendata.com/renminribao/) 的**某日列表页**中，提取当天的**全部文章标题**。

本包职责单一，与语录业务完全解耦：

- ✅ 不含关键词过滤（不关心"毛主席语录"）
- ✅ 不含正文提取
- ✅ 不读写 `maozedong_quotes.db`
- ✅ 独立日志（`people_daily_titles.log`）
- ✅ 独立数据库（`people_daily_titles.db`，可用 `--db` 覆盖）

> 用途：后续可按不同主题对新闻做分类、筛选；标题可自由流通给下游环节。

---

## 用法

```bash
# 单日：打印全部标题到 stdout
python -m crawlers.people_daily_titles --date 1965-01-01

# 日期区间
python -m crawlers.people_daily_titles --start 1965-01-01 --end 1965-01-03

# 持久化到独立数据库（默认 people_daily_titles.db）
python -m crawlers.people_daily_titles --date 1965-01-01 --output db

# 打印 + 入库
python -m crawlers.people_daily_titles --start 1965-01-01 --end 1965-01-03 --output both

# 指定独立数据库路径
python -m crawlers.people_daily_titles --date 1965-01-01 --output db --db /tmp/my_titles.db

# JSON Lines 输出（便于管道接入下游程序）
python -m crawlers.people_daily_titles --date 1965-01-01 --json

# 冒烟测试（抓单日，默认今天）
python -m crawlers.people_daily_titles --test 1965-01-01
```

### 统计模式：版面 + 字数（`--stats`）

为已入库的文章抓版面页、按锚点提取正文并统计字数，存入 `article_stats` 表，供后续数据分析。

```bash
# 按主题关键词统计（keywords/education.toml 命中 256 篇）
python -m crawlers.people_daily_titles --stats --theme keywords/education.toml

# 按日期区间统计
python -m crawlers.people_daily_titles --stats --start 1974-12-01 --end 1975-04-30

# 统计全部标题库
python -m crawlers.people_daily_titles --stats
```

- 同一版面页只请求一次（按 `edition_url` 分组），可断点续跑（`url` 唯一，已统计的自动跳过）
- 字数口径：`char_count` = 正文非空白字符数（含标点，已剔除标题行与页面噪音行），`hanzi_count` = 汉字数；`content` 列保存提取的正文全文
- 提取不到正文或版面页抓取失败的记录以 `NULL` 计数入库，便于排查

### 输出方式（`--output`，由用户选择）

| 值 | 行为 |
|----|------|
| `print`（默认） | 标题打印到 stdout，可管道/重定向给下一个处理环节 |
| `db` | 只写入独立数据库 |
| `both` | 两者都要 |

**stdout 只输出标题数据**；日志写 `people_daily_titles.log` 和 stderr，不污染管道。

---

## 在 Python 代码中调用（流通给原处理环节）

```python
from crawlers.people_daily_titles import get_day_titles, ArticleTitle

titles = get_day_titles("1965-01-01")   # list[ArticleTitle]，失败返回 None
for t in titles:
    print(t.date, t.edition, t.title, t.url)
```

`ArticleTitle` 字段：`date` / `edition`（版面名）/ `edition_url` / `title` / `url`（含锚点）/ `anchor`。

原始语录爬虫 `crawlers.people_daily_quote_crawler` 已改为调用本包获取标题，再在自身环节做关键词过滤。

---

## 独立数据库

默认文件：项目根 `people_daily_titles.db`（可用 `--db` 覆盖，SQLite）。

表 `day_titles`：

| 列 | 说明 |
|----|------|
| `id` | 自增主键 |
| `date` | 日期 YYYY-MM-DD |
| `edition` | 版面名（如"第1版"） |
| `edition_url` | 版面页 URL |
| `title` | 文章标题 |
| `url` | 文章完整 URL（含 #锚点，唯一键，重复执行不产生重复行） |
| `anchor` | 锚点 |
| `created_at` | 入库时间 |

---

## 包结构

```
people_daily_titles/
├── __init__.py    — 导出 ArticleTitle / get_day_titles / iter_day_titles / main
├── __main__.py    — python -m 入口
├── _config.py     — Config dataclass + ArticleTitle 数据模型
├── _fetcher.py    — HTTP 请求 + 指数退避重试（惰性 Session 单例）
├── _parser.py     — 列表页 → 全部标题（纯函数，无全局依赖）
├── _core.py       — 编排：build_date_url / get_day_titles / iter_day_titles
├── _db.py         — 独立数据库读写（url 唯一去重）
├── _stats.py      — 统计模式：版面页抓取 + 锚点提取正文 + 字数入库
├── _cli.py        — argparse + main()（print/db/both 输出分发 + --stats 统计模式）
├── _test.py       — 单日冒烟测试（--test）
└── README.md
```

## 模块职责

| 模块 | 职责 |
|------|------|
| `_parser.py` | 纯函数解析：`div.card`(版面) → `p.card-text > a`(标题)，返回全部标题 |
| `_core.py` | 构造列表页 URL → 请求 → 解析，按日编排 |
| `_db.py` | 独立 SQLite 持久化，`INSERT OR IGNORE` 幂等 |
| `_cli.py` | 输出方式选择（print/db/both）、JSON Lines、日期区间 |

## 列表页结构约定

日期页 URL：`https://cn.govopendata.com/renminribao/{年}/{月}/{日}/`，页面中：

- 每个 `div.card` = 当天一个版面
- `div.card-header > a` = 版面名 + 版面页链接
- `div.card-body` 内每个 `p.card-text > a` = 一篇文章标题（href 含 `#锚点`）
