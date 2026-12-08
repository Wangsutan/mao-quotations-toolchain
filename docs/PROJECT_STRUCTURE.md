# 《毛主席语录扩展版》项目结构与数据流向

> ⚠️ **跨项目的数据流已汇总到独立文档**：
> [`数据流向总览.md`](数据流向总览.md) —— 覆盖本项目与「① 语录数据工具」「③ quotations APP」
> 「④ mao-banner」四套系统的**所有权规则、标准作业流程、已验证的踩坑清单**。
> 本文（最后更新 2026-07-27）只讲本项目**内部**结构，**部分数字已过时**（例如去重语录种类、
> 与经典版比较使用的 `classic_quotes.db` 条数），涉及跨项目取数请以总览文档与
> `python -m verify_io` 的产出口径为准。

> 最后更新时间：2026-07-27
> 重构记录：`get_quotes.py` 单文件 → `get_quotes/` 包（2026-07-27）

---

## 一、项目总览

本项目的目标是从《人民日报》历史档案中系统性地搜集、整理、分析、对比"毛主席语录"的刊载情况，生成一份"扩展版"语录集（相对于1964/65年出版的经典《毛主席语录》"小红本"），并输出为 PDF 书籍、可视化图表和研究报告。

**核心成果：** SQLite 数据库 `maozedong_quotes.db`，包含 3,925 条文章记录（日期范围 1964-11-03 至 1978-03-25），其中标题为"毛主席语录"的共 3,758 条。

---

## 二、目录结构

```
毛主席语录扩展版/
├── maozedong_quotes.db          # 核心数据库（SQLite，3,925条）
├── crawlers/                    # 【爬虫】采集层
│   ├── get_quotes/              # 【爬虫②】内容补全爬虫（包结构）
│   │   ├── __init__.py          # 导出 main()
│   │   ├── __main__.py          # python -m 入口
│   │   ├── _config.py           # 配置 + 类型定义
│   │   ├── _db.py               # 数据库操作
│   │   ├── _extractor.py        # HTML 解析 + 语录提取
│   │   ├── _fetcher.py          # HTTP 请求 + 重试
│   │   ├── _batch.py            # 并发批处理
│   │   ├── _cli.py              # CLI 参数解析
│   │   ├── _test.py             # 单条 URL 测试
│   │   └── README.md
│   └── people_daily_quote_crawler/  # 【爬虫①】初始发现爬虫
│       ├── __init__.py          # 导出 run_crawler()
│       ├── __main__.py          # python -m 入口
│       ├── _config.py           # Config dataclass
│       ├── _db.py               # 数据库初始化与存储
│       ├── _fetcher.py          # HTTP 请求 + 重试
│       ├── _parser.py           # HTML 解析（关键词搜索 + 正文提取）
│       ├── _crawler.py          # 爬虫编排层
│       ├── _cli.py              # 命令行参数
│       └── README.md
│   └── people_daily_titles/     # 【独立功能】每日全部文章标题提取（无关键词过滤）
│       ├── __init__.py          # 导出 ArticleTitle/get_day_titles/iter_day_titles/main
│       ├── __main__.py          # python -m 入口
│       ├── _config.py           # Config dataclass + ArticleTitle 数据模型
│       ├── _db.py               # 独立数据库读写（people_daily_titles.db）
│       ├── _fetcher.py          # HTTP 请求 + 重试
│       ├── _parser.py           # 列表页 → 全部标题（纯函数）
│       ├── _core.py             # 编排：get_day_titles/iter_day_titles
│       ├── _cli.py              # CLI（--output print/db/both 由用户选择）
│       ├── _test.py             # 单日冒烟测试
│       └── README.md
├── get_quotes.log               # 爬虫日志（语录爬虫）
├── people_daily_titles.log      # 标题提取日志（独立）
├── pyproject.toml               # Python 项目配置（uv 管理）
├── uv.lock                      # 依赖锁定
├── .python-version              # Python 版本
├── docs/                        # 项目文档
│   ├── project_structure.dot    # Graphviz 项目结构图
│   ├── PROJECT_STRUCTURE.md     # 项目结构与数据流向说明
│   ├── prompt.md                # 项目初始需求文档（AI prompt）
│   ├── SQL_commands.md          # 常用 SQL 查询备忘
│   └── 工作进度.md              # 当前状态与后续待办
│
├── pipeline/                    # 【数据处理】清洗、拆分、合并、统计、导出
│   ├── engine/                  # Python 管线 (10 模块)
│   │   ├── __init__.py          # 导出 main()
│   │   ├── __main__.py          # python -m 入口
│   │   ├── _cli.py              # argparse + 编排
│   │   ├── _config.py           # 配置加载
│   │   ├── _db.py               # 数据库查询
│   │   ├── _logger.py           # 日志设置
│   │   ├── _cleaner.py          # 内容清洗 + 噪音过滤
│   │   ├── _splitter.py         # 合并 + 拆分策略
│   │   ├── _processor.py        # 两轮流水线编排
│   │   ├── _analyzer.py         # 统计去重 + 打印
│   │   ├── _exporter.py         # CSV 保存导出
│   │   └── config_default.json  # 默认配置（240 条）
│   ├── __init__.py              # 重导出 engine.main()
│   ├── __main__.py              # python -m pipeline 入口
│   ├── rust_quote_converter/    # Rust CSV→JSON 格式转换
│   │   ├── src/
│   │   ├── Cargo.toml
│   │   └── Cargo.lock
│   ├── quote_config.json        # 运行时配置（gitignored）
│   ├── logs/                    # 运行日志（gitignored）
│   └── output/                  # 分析结果 CSV（gitignored）
├── products/                   # 【发布产品】最终面向用户的产出
│   ├── generate_pdf/                # 【PDF生成】LaTeX 书籍排版
│   ├── main.py                  # 从 JSON 生成 .tex
│   ├── full_export.json         # 来源数据（手工整理的完整语录 JSON）
│   ├── selected_quotes.tex      # 生成的 LaTeX 源码
│   ├── selected_quotes.pdf      # 最终 PDF 成品
│   ├── 编者按.md                 # 编者按语
│   ├── mao.png / mao.jpg        # 毛泽东像
│   ├── linbiao.jpeg             # 林彪题词
│   └── sources/                 # 来源图片
│
│   ├── calendar_mao_quotes/         # 【Web浏览】语录日历
│   ├── index.ts                 # Bun HTTP 服务器
│   ├── views/index.html         # 前端日历界面
│   ├── package.json             # 依赖声明
│   └── tsconfig.json            # TypeScript 配置
│
├── products/report/visualize/                   # 【可视化】语录刊发热力图
│   ├── main.py                  # 三张热力图生成
│   ├── 语录热力图_独立刊发.png
│   ├── 语录热力图_包含所有.png
│   └── 语录热力图_其他包含.png
│
├── products/report/                      # 【研究报告】人工调研与分析
│   ├── report.md                # 完整研究报告
│   ├── 毛主席语录扩展版（以1965年为例人工试运行）.md
│   └── Pictures/                # 报纸截图
│
│   ├── main.py                  # 导入/导出工具
│   ├── compare_quotes.py        # 精确匹配 + 语义匹配（sentence-transformers）
│   ├── check_diff.py            # 差异检查
│   ├── analysis_json_file.py    # JSON 分析
│   ├── classic_quotes.db        # 经典语录数据库
│   ├── comparison_report.txt    # 对比报告
│   ├── comparison_result.json   # 对比结果
│   ├── full_export.json         # 全集 JSON
│   ├── exported_quotes.json     # 导出的经典语录
│   ├── complete_quotes.json     # 完整语录集
│   └── README.md
│
├── products/report/quotes_early/                # 【早期分析】1965-1966 人工统计
│   ├── csv2md.py                # CSV→Markdown 转换
│   ├── 早期语录.csv             # 人工整理的早期数据
│   ├── 早期语录_排序输出.md      # 排序后的 Markdown 表格
│   └── pyproject.toml
├── products/与经典版《毛主席语录》比较/     # 【对比分析】与经典版语义对比
│   ├── compare_quotes/            # 语义比对引擎（6 模块）
│   │   ├── _matcher.py            # 精确匹配 + 向量相似度
│   │   ├── _output.py             # 文本报告 + JSON 输出
│   │   └── _cli.py                # CLI 入口
│   ├── data/
│   │   └── classic_quotes.db      # 经典版语录数据库
│   ├── output/                    # 比对结果（gitignored）
│   ├── prompt.md                  # 原始需求文档
│   └── README.md
│
├── reconciliation/             # 【数据校验】找遗漏 + 补缺工作流
│   ├── check_records/           # 【爬虫记录】日志分析与缺失日期记录
│   │   ├── missing_date_analyzer/   # Rust 日志分析器
│   │   │   ├── src/main.rs      # 爬虫失败日期分析
│   │   │   └── Cargo.toml
│   │   ├── records/             # 各年份爬取终端输出存档
│   │   │   ├── records_19630101_19631231.txt
│   │   │   ├── records_19640101_19641231.txt
│   │   │   ├── records_19650101_19761231.txt
│   │   │   ├── records_19770101_19781231.txt
│   │   │   └── records_19790101_19791231.txt
│   │   └── README.md
│   └── 补遗/                    # 【补遗导入】补充遗漏数据
│       ├── __init__.py 与各模块    # CSV→数据库导入工具
│       ├── 补遗.csv              # 人工整理的遗漏数据
│       ├── records_result.txt    # 分析结果(引用 check_records/)
│       └── README.md
│
├── products/report/其他非语录素材/         # 【非语录素材】非"毛主席语录"的相关报道
│   ├── main.py                  # CSV 排序
│   ├── 其他.csv                 # 原始数据
│   └── 其他_排序.csv            # 排序后数据
│
│   ├── diff.sh                  # HTML diff 脚本
│   ├── diff.txt                 # diff 结果
│   ├── 去重.csv                 # 去重结果
│   └── 人民日报 1977-03-05...   # 对比用 HTML 文件
│
├── sources/                     # 【源素材】报纸PDF与网页存档
│   ├── 人民日报PDF/
│   │   ├── check_pdfs.rb        # PDF 校验脚本
│   │   ├── extract_pdfs_simple.rb  # PDF 提取脚本
│   │   ├── pdfs_extracted/      # 提取出的 PDF 文件
│   │   └── pdf_zip/             # 原始 PDF 压缩包
│   ├── 人民日报网页/             # 网页存档
│   └── db_backup/               # 数据库备份（gitignored）
│       ├── maozedong_quotes_20260626.db
│       ├── maozedong_quotes_add.db
│       ├── maozedong_quotes_all.db
│       └── maozedong_quotes_crawler.db
```

---

## 三、核心数据模型

### 3.1 articles 表（`maozedong_quotes.db`）

```sql
CREATE TABLE articles (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    date             TEXT,         -- 出版日期，如 "1965-10-13"
    edition          TEXT,         -- 版面，如 "第1版"
    title            TEXT,         -- 文章标题，核心字段
    content          TEXT,         -- 语录正文内容
    url              TEXT UNIQUE,  -- 来源 URL
    matched_keyword  TEXT,         -- 匹配的关键词（默认"毛主席语录"）
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**数据规模：** 3,925 条 | **日期范围：** 1964-11-03 至 1978-03-25

### 3.2 语录类型的三种标题区分

以 `title` 字段为准，存在三种层次的查询：

| SQL 条件 | 含义 | 条数 |
|---------|------|------|
| `title = '毛主席语录'` | **独立刊发的语录**（报头专栏/专题） | ~3,758 |
| `title LIKE '%毛主席语录%' AND title != '毛主席语录'` | **包含关键词的其他文章**（语录板、报道、评论等） | ~167 |
| `title LIKE '%毛主席语录%'` | **上述两者之和** | ~3,925 |

---

## 四、数据流向与项目结构

项目的数据流向和模块关系使用 **Graphviz** 描述，源文件为 [`project_structure.dot`](docs/project_structure.dot)。

渲染方式：
```bash
dot -Tpng docs/project_structure.dot -o project_structure.dot.png
dot -Tsvg docs/project_structure.dot -o project_structure.dot.svg
```

> `.dot` 源文件纳入版本控制，生成的 `.png` / `.svg` / `.pdf` 被 `.gitignore` 排除。

---

## 五、各子项目详述

### 5.1 爬虫①：`crawlers/people_daily_quote_crawler/`

**角色：** 初始发现爬虫，首次遍历《人民日报》电子版页面，发现所有含"毛主席语录"标题的文章。

**工作流程：**
1. 遍历指定日期范围（默认 1979-01-01 至 1979-12-31，可在 `config.py` 中调整）
2. 调用 [`crawlers/people_daily_titles`](#53-独立功能crawlerspeople_daily_titles) 获取当日全部文章标题（无关键词过滤）
3. 在返回的标题中搜索包含"毛主席语录"的条目
4. 获取锚点（anchor）后，尝试从版面页面（edition_url）中提取正文
5. 将结果存入 `maozedong_quotes.db`，必要时 content 仅存占位文本

**关键配置项（config.py）：**
- `START_DATE` / `END_DATE`：日期范围
- `KEYWORDS`：匹配关键词（默认 `["毛主席语录"]`）
- `REQUEST_INTERVAL`：请求间隔（默认 1秒）
- `DB_FILE`：数据库文件名（默认 `maozedong_quotes.db`）

### 5.2 爬虫②：`crawlers/get_quotes/`（Python 包）

**角色：** 内容补全爬虫。当爬虫①未能获取到真实语录正文（content 仅为占位词"毛主席语录"）时，重新抓取并更新 content。2026-07-27 从单文件重构为包结构。

**包结构：**
```
get_quotes/
├── __init__.py    # 导出 main()
├── __main__.py    # python -m crawlers.get_quotes 入口
├── _config.py     # Config dataclass（batch_size、workers、timeout 等）
│                  # Record / FetchResult NamedTuple
├── _db.py         # 数据库连接、查询待更新、更新内容、统计
├── _extractor.py  # HTML 解析：3 种提取策略 + 噪音过滤
├── _fetcher.py    # HTTP 请求 + 重试（惰性 Session 单例）
├── _batch.py      # ThreadPoolExecutor 并发编排 + 批量写库
├── _cli.py        # argparse 参数解析 + main() 分发 + 日志初始化
└── _test.py       # 单条 URL 测试（--test）
```

**工作流程：**
1. 查询 `articles` 表中 content = '毛主席语录'、来源为 govopendata.com 的记录
2. 使用 ThreadPoolExecutor（5 workers）× 分批（每批10条）× 重试（2次）
3. 尝试三种 HTML 解析策略提取正文（三种策略优先级不变）
4. 批量更新数据库

**调用方式：**
```bash
python -m crawlers.get_quotes                # 全量更新
python -m crawlers.get_quotes --count        # 统计待更新记录数
python -m crawlers.get_quotes --test [url]   # 测试单个 URL
python -m crawlers.get_quotes --limit N      # 限制处理 N 条
```

**重构要点：**
- 单文件 402 行 → 7 个职责清晰的内部模块 + `__init__.py` + `__main__.py`（净增 142 行）
- 全局常量 → `Config` dataclass 集中管理
- 裸 `Tuple` 类型别名 → `Record` / `FetchResult` NamedTuple
- `sys.argv` 手写分支 → `argparse`
- 每请求新建 `Session` → 惰性单例复用
- 3 份重复的噪音过滤循环 → `_is_noise_line()` + `_clean_extracted_lines()`
- 消除 `print()` + `logger.info()` 重复对，统一日志输出
- 通过 ruff format / ruff check / mypy 类型检查全覆盖

### 5.3 独立功能：`crawlers/people_daily_titles/`

**角色：** 从《人民日报》某日列表页中提取「全部文章标题」，与语录业务完全解耦——不含关键词过滤、不含正文提取、不读写 `maozedong_quotes.db`。可独立运行，也可作为库被其他环节调用（爬虫①已改为调用本包获取标题）。

**用途：** 后续可按不同主题对新闻做分类、筛选。

**输出方式（`--output`，由用户选择）：**
- `print`（默认）：标题打印到 stdout，可管道/重定向流通给下一个处理环节
- `db`：持久化到独立数据库 `people_daily_titles.db`（可用 `--db` 覆盖）
- `both`：两者都要

**常用命令：**
```bash
python -m crawlers.people_daily_titles --date 1965-01-01
python -m crawlers.people_daily_titles --start 1965-01-01 --end 1965-01-03 --output both
python -m crawlers.people_daily_titles --date 1965-01-01 --json
python -m crawlers.people_daily_titles --stats --theme keywords/education.toml   # 统计模式：版面+字数
```

**库调用：**
```python
from crawlers.people_daily_titles import get_day_titles
titles = get_day_titles("1965-01-01")  # list[ArticleTitle]，失败返回 None
```

### 5.4 数据处理：`pipeline/`

**角色：** 核心数据处理管线，将原始数据库记录清洗、合并、拆分、统计，输出结构化 CSV。

**处理步骤：**
1. **查询：** 从 DB 读 `title = '毛主席语录'` 的 3,000+ 条记录
2. **清洗：** 去除无效内容、规范化标点
3. **排除：** 移除纯标题/出处行（如"专栏：毛主席语录"、"《毛泽东选集》第五卷"等）
4. **合并：** 对特定多行语录按规则合并（如"领导我们事业的核心力量…「+」指导我们思想的理论基础…"→一条）
5. **拆分：** 对包含多条语录的文本按规则拆分（如包括"千万不要忘记阶级和阶级斗争「+」阶级斗争，一抓就灵"→两条）
6. **去重：** 按规范化内容去重
7. **统计：** 计算出现频率、最早/最晚日期、TOP50 等

**输出：**
| 文件 | 内容 |
|------|------|
| `语录统计分析_整理版.csv` | 去重后的完整统计（含频率、日期范围、来源URL） |
| `语录TOP50.csv` | 刊发频次 TOP50 |
| `语录详细清单_合并后.csv` | 去重后的所有语录详情 |
| `多行语录_待审核.csv` | 未被拆分的多行语录（人工审核用） |

**配置（`quote_config.json`）：** 定义了 80+ 特殊标题模式、9 条合并规则、60+ 条独立语录模式、20+ 条排除规则。

### 5.5 数据导出：`pipeline/rust_quote_converter/`

**角色：** 将 `pipeline/` 输出的 CSV 转换为 JSON 格式，供下游（如 generate_pdf/）使用。

**用法：** `cargo run -- <输入CSV> <输出JSON>`

### 5.6 PDF 生成：`products/generate_pdf/`

**角色：** 从 JSON 数据生成 LaTeX 书籍，编译为 PDF。

**书籍结构：**
1. 标题页（含 Mao 头像 PNG）
2. 红色大字页："全世界无产者，团结起来"
3. 标准像页（mao.jpg）+ 四伟大口号
4. 林彪题词（linbiao.jpeg）
5. 编者按
6. 正文语录（按首次刊载日期排序）
7. 页码从正文开始

**数据来源（2026-09-23 起）：** 不再是手工中间件，而是 ① `语录数据工具` 的库
`db_io --mode export` 导出的 `full_export.json`；标准三步（导出 → `main.py` 组稿 →
`compile.rb` 编译）与验收口径见 [`数据流向总览.md`](数据流向总览.md) §4-E。

**编辑器：** 主要使用 LaTeX（`xelatex`），依赖 `ctex` 宏包处理中文。

### 5.7 Web 日历：`products/calendar_mao_quotes/`

**角色：** 提供交互式日历界面浏览语录，支持查看原文 PDF。

**技术栈：** Bun + TypeScript + SQLite

**API：**
| 路由 | 功能 |
|------|------|
| `GET /api/month/:year/:month` | 获取某月有语录的日期 |
| `GET /api/month-pdfs/:year/:month` | 获取某月有 PDF 的日期 |
| `GET /api/quote/:date` | 获取某日语录详情 |
| `GET /api/pdf/:date` | 获取 PDF 原版报纸 |
| `GET /` | 返回日历 HTML 界面 |

**特色：** 读取本地 `sources/人民日报PDF/pdfs_extracted/` 目录下的 PDF 文件，与数据库日期关联。

### 5.8 可视化：`products/report/visualize/`

**角色：** 生成三张按月统计的热力图，展示语录刊发的时空分布。

**三张图分别对应：**
- 语录热力图_独立刊发.png：`title = '毛主席语录'`
- 语录热力图_包含所有.png：`title LIKE '%毛主席语录%'`
- 语录热力图_其他包含.png：包含"毛主席语录"但不是 '毛主席语录'

**技术栈：** Python + pandas + matplotlib + seaborn


### 5.9 与经典版比较：`products/与经典版《毛主席语录》比较/`

**角色：** 将人民日报刊载的语录与1964/65年经典版（"小红本"）《毛主席语录》进行逐条比对。

**方法：**
1. **精确匹配：** 清洗标点符号后逐字符比较
2. **语义匹配：** 使用 sentence-transformers（`paraphrase-multilingual-MiniLM-L12-v2`）计算余弦相似度，阈值可调（默认 0.85）
3. 输出匹配/部分匹配/未匹配三类结果

**数据来源：** `data/classic_quotes.db`。⚠️ 这份是**① 语录数据工具的人工复制快照**，
不是本项目的产物，也不保证最新 —— 更新与同步方式见 [`数据流向总览.md`](数据流向总览.md) §4-C1、§5.1。

### 5.10 其他子项目

| 子项目 | 作用 |
|--------|------|
| `products/report/quotes_early/` | 人工整理早期（1965-1966）语录统计，CSV→Markdown |
| `products/与经典版《毛主席语录》比较/` | 将人民日报语录与经典版逐条语义对比 |
| `products/report/其他非语录素材/` | 整理标题含"毛主席语录"但非语录本身的报道 |
| `reconciliation/补遗/` | 人工发现爬虫遗漏后，通过 CSV 批量补入数据库 |
| `reconciliation/check_records/` | 爬虫运行记录与缺失日期分析 |
| `reconciliation/同版面多条语录处理/` | 处理同日同版多条语录的 HTML diff 去重 |
| `sources/` | 原始素材库（PDF 版人民日报、网页存档） |

---

## 六、研发管线总览

参见 [`project_structure.dot`](docs/project_structure.dot) 中的数据流边（`->`）定义。

管线简示：

```
采集层  →  核心数据库  →  处理层  →  输出层 / 研究层
```

详细层级和模块间关系以 `.dot` 图为准。

---

## 七、关键数字

| 指标 | 数值 |
|------|------|
| 数据库总记录数 | 3,925 条 |
| 独立语录（title = '毛主席语录'） | ~3,758 条 |
| 其他语录相关文章 | ~167 条 |
| 去重后的语录种类 | 1,170 种 |
| 日期范围 | 1964-11-03 至 1978-03-25 |
| 仅出现1次的语录 | 743 种（63.5%） |
| 出现≥10次的语录 | 66 种 |
| 出现≥50次的语录 | 7 种 |
| 出现最多的语录 | "全世界各国人民的正义斗争，都是互相支持的。"（264次） |
| 经典版《毛主席语录》语录数 | ~427 条（33专题） |

---

## 八、值得注意的设计特点

1. **分层爬取策略：** 先发现（爬虫①）→ 后补全（爬虫②），使用了 Python 多线程并发
2. **混合清洗策略：** 规则引擎（正则配置）驱动，支持精确合并/拆分 + 基于已有数据库的智能拆分
3. **语义去重：** `stats_analyzer.py` 中的 `normalize_quote_content()` 统一标点符号后进行去重
4. **跨语言对比：** 使用多语言 sentence-transformers 模型做模糊匹配
5. **多格式输出：** 同一数据可导出为 CSV、JSON、LaTeX/PDF，以及通过 Web 界面交互式浏览
6. **离线素材补充：** 对于 GOV 网站缺失的日期，通过 JOJO 看报的 PDF 版本人工补充，通过 `reconciliation/补遗/` 工具导入
7. **全手动早期验证：** 1965-10 至 1966-01 的刊载历史由人工逐版审阅，验证爬虫正确性

---

*本文件基于对源代码、配置文件和输出产物的静态分析生成，未经实际运行验证逻辑正确性。*
