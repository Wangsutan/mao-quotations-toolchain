# 人民日报专题刊载的《毛主席语录》—— 采集·清洗→组稿→排版 全流程工具链

从《人民日报》历史档案里**自动化采集**「毛主席语录」相关报道，经清洗、核对、入库，
再**组稿成 LaTeX、编译成书（A5）**，并配套**封面／包封／宣传页**与**在线发布**的完整工具链。

> **本仓库只含代码与文档，不含语料。**
> 813 条语录正文、数据库、抓取到的报纸扫描件与页面 HTML 均**不在**本仓库内——
> 它们来自第三方（《人民日报》历史档案网站等），版权与传播责任需自行评估。
> 想跑通全流程，请自备数据源，或只使用「组稿 → 排版」这一段（见下文「离线试跑」）。

## 一、流程总览

```
外部源（人民日报历史档案 / 看报站点）
        │  crawlers/            发现标题、抓正文、补遗
        ▼
maozedong_quotes.db  ──► pipeline/（清洗→排除→合并→拆分→统计）
        │                        │
        │                        ├─► CSV 统计（热力图、TOP 榜）
        │                        ▼
        │                 rust_quote_converter ──► quotes_export.json
        ▼
data-tool/（语录库：db_io 导入/导出、verify_io 差异校验、clean_punct 字格检查）
        │  db_io --mode export
        ▼
products/generate_pdf/（main.py 组稿 → selected_quotes.tex → xelatex 编译）
        │
        ├─► products/promo/（封面四页／包封／A4 宣传页）
        └─► scripts/（发布到自有服务器）
```

## 二、目录

| 目录 | 内容 |
|---|---|
| `crawlers/` | 采集层：`people_daily_quote_crawler`（按关键词抓正文）、`people_daily_titles`（每日标题）、`get_quotes`（正文补全） |
| `pipeline/` | 数据处理：Python 管线（清洗/排除/合并/拆分/统计）＋ Rust 转换器 `rust_quote_converter` |
| `reconciliation/` | 校验：`补遗`（人工发现遗漏后回灌）、`check_records` |
| `data-tool/` | 语录库工具：`db_io`（导入导出）、`verify_io`（差异校验）、`clean_punct`（字格检查）、`publish.rb` |
| `products/generate_pdf/` | **组稿与排版**：`main.py` 生成 tex，`compile.rb` 调 XeLaTeX 编译 |
| `products/promo/` | **封面体系**：`coverD.tex`（封一～封四）、`coverWrap.tex`（包封含书脊）、`build_flyer.py`（A4 宣传页）、`md2a4.py`（说明文档排版） |
| `products/calendar_mao_quotes/` | Bun + TypeScript 的日历网页（可选） |
| `docs/` | 流程文档、踩坑记录、数据流向总览 |

## 三、依赖

- Python 3.12+（`uv` 管理，见 `pyproject.toml` / `uv.lock`）
- Rust（`pipeline/rust_quote_converter`）
- TeX Live（XeLaTeX + ctex + xurl）；本工程作者用用户态 `~/texlive/2026`
- Bun（仅日历网页需要）
- 中文字体（见下）

```bash
# 取开源中文字体（思源宋体/黑体；楷体、仿宋用 TeX Live 自带 Fandol）
bash scripts/fetch-fonts.sh
```

## 四、跑「组稿 → 排版」这一段（不需要语料采集）

```bash
cd products/generate_pdf
python3 main.py --date '2026 年 9 月 24 日'    # 读 full_export.json，写 selected_quotes.tex
xelatex -interaction=nonstopmode selected_quotes.tex   # 跑两遍（TikZ overlay 需要第二遍）
```
`full_export.json` 是语录库的导出格式（`{quotes:[{text,source,createdAt,collections,...}]}`），
把任何符合该结构的 JSON 放进去即可排；**不要**用未校对的数据直接出书。

封面与包封：

```bash
cd products/promo
xelatex coverD.tex && xelatex coverD.tex        # 封一～封四（A5）
xelatex coverWrap.tex && xelatex coverWrap.tex  # 包封（含书脊，尺寸见文件头注释）
```

## 五、许可与边界

- **代码**：MIT（见 `LICENSE`）。文档：CC BY 4.0。
- **语料不在本仓库**，也不在 MIT/CC 的授权范围内。本项目作者不随仓库分发任何《人民日报》原文。
- 文本内容的传播、出版与合规责任由使用者自行承担。
- 字体：思源宋体/黑体为 OFL；楷体/仿宋使用 TeX Live 的 Fandol（免费）。仓库**不含**任何商业字体文件。


## 成品电子文件（dist/）

`dist/mao-quotations.pdf` 是**可直接打印装订的成品**：A5，194 页 = 封面四页（封一～封四）+ 正文 190 面。
字体全部嵌入（思源宋体/黑体、Fandol、Latin Modern），不依赖本机字体，交印厂即可出片。

- 下载：https://github.com/Wangsutan/mao-quotations-toolchain/raw/main/dist/mao-quotations.pdf
- 说明：本文件包含整理后的语录正文，仅用于个人欣赏、自行打印与收藏；**请勿商业使用**。
  语录文本源自《人民日报》原刊，权利属于原刊与权利人。仓库中其余部分（代码、流程文档）才是 MIT / CC BY 4.0 授权范围。

## 六、已知边界（踩过的坑，文档里都有）

- 数据库导入是**破坏性**的（先 DELETE 再 INSERT），导入前必须备份；
- 重导会清空人工补的分类标签，`publish.rb` 有「标签闸」；
- 语料里的半角字符属**语料本体**，归一应在展示层做，不要回写数据库；
- LaTeX 排版：TikZ `overlay` 必须编译两遍；封面上书脊位置由成品宽度决定，改开数必须重出包封。

细节见 `docs/数据流向总览.md`、`docs/封面与宣传页渲染流程-20261207.md`。
