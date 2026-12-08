# 与经典版《毛主席语录》比较

将 `pipeline/` 产出的人民日报刊载语录，与经典版《毛主席语录》（"小红本"，427 条）
进行逐条语义比对，输出匹配/部分匹配/未匹配三类结果。

## 用法

```bash
HF_ENDPOINT=https://hf-mirror.com uv run python -m compare_quotes
```

## 数据

数据库 `data/classic_quotes.db` 由独立的「语录数据工具」维护（含 `db_io` 导入导出、
`verify_io` 差异校验等功能）。更新数据后手动复制到此目录即可同步。

## 目录

```
与经典版《毛主席语录》比较/
├── compare_quotes/     语义比对引擎
├── data/               经典版语录数据库
├── output/             比对结果（gitignored）
├── prompt.md           原始需求文档
└── README.md
```
