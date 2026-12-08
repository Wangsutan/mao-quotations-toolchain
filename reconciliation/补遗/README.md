# 补遗 — 遗漏数据补充工具

## 用途

当爬虫未能覆盖某些日期的数据时（网站不可用、PDF 存档离线等），
通过人工从 PDF 版《人民日报》整理遗漏内容，用本工具批量补入数据库。

## 文件

| 文件 | 说明 |
|------|------|
| `补遗.csv` | 人工整理的遗漏数据，按 `add.py` 要求的格式录入 |
| `add.py` | 读取 CSV → 检查是否存在 → 批量 `INSERT` 到 `maozedong_quotes.db` |
| `records_result.txt` | `reconciliation/check_records/missing_date_analyzer/` 的分析结果，标明哪些日期需要补遗 |

## 工作流程

工作流图（Graphviz）：[`supplement_workflow.dot`](supplement_workflow.dot)

```bash
dot -Tpng supplement_workflow.dot -o supplement_workflow.dot.png
```

1. 运行 `missing_date_analyzer`，找出爬取失败的日期，结果写入 `records_result.txt`
2. 人工查阅 `records_result.txt`，从 PDF 存档中找到对应日期的报纸，摘录语录
3. 整理成 `补遗.csv`
4. 运行 `python -m reconciliation.补遗` 导入数据库

```bash
python -m reconciliation.补遗                    # 导入
python -m reconciliation.补遗 --dry-run         # 预览模式，不写入
python -m reconciliation.补遗 --csv ./xxx.csv   # 自定义 CSV 路径
```

## 关联项目

- [`reconciliation/check_records/missing_date_analyzer/`](../check_records/missing_date_analyzer/) — 分析哪些日期需要补遗
- `maozedong_quotes.db` — 目标数据库（与 `people_daily_quote_crawler/` 和 `get_quotes/` 共用）
