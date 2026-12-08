# check_records — 爬取记录与缺失日期分析

## 用途

记录爬虫运行的结果，分析爬取失败的日期，为研究报告提供缺失数据清单。

## 文件

### 爬取记录

`records/` 目录下的文件 — **手工复制**的爬虫运行终端输出（非程序生成），按时间区间分文件：

> 运行 `python -m crawlers.people_daily_quote_crawler --start 1963-01-01 --end 1979-12-31` 后将终端输出手动粘贴保存至此。

| 文件 | 区间 |
|------|------|
| `records/records_19630101_19631231.txt` | 1963 年全年（无语录，试水） |
| `records/records_19640101_19641231.txt` | 1964 年 |
| `records/records_19650101_19761231.txt` | 1965–1976 年（主力区间） |
| `records/records_19770101_19781231.txt` | 1977–1978 年 |
| `records/records_19790101_19791231.txt` | 1979 年 |

内容为 `people_daily_quote_crawler` 运行时的标准输出原样保存，可用于对照检查哪些日期实际发现了语录。

### 缺失日期分析工具

`missing_date_analyzer/` — Rust CLI 工具，分析 `get_quotes.log`，自动找出三次重试全部失败的日期。

**用法：**
```bash
cd reconciliation/check_records/missing_date_analyzer
cargo run -- --dir /path/to/logs
cargo run -- --dir /path/to/logs --verbose   # 输出详细失败日期列表
```

**输出示例（来自 `report/report.md` 引用）：**
```
网页获取完全失败总天数: 49
- 1963-05-12 (失败 1 天)
- 1963-08-14 至 1963-08-19 (失败 6 天)
- 1971-01-01 至 1971-01-31 (失败 31 天)
（共计 10 段，49 天）
```

**技术栈：** Rust + `chrono` / `rayon`（并行解析） / `regex` / `clap`

### 关联项目

分析结果（失败日期列表）输出到 [`../补遗/records_result.txt`](../补遗/records_result.txt)，作为人工补遗的线索——查出哪些日期网站不可用后，通过 PDF 存档手动补充遗漏的语录。
