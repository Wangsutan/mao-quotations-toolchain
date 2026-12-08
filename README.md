# 人民日报专题刊载的《毛主席语录》—— 采集·清洗→组稿→排版 全流程工具链

从《人民日报》历史档案里**自动化采集**「毛主席语录」相关报道，经清洗、核对、入库，
再**组稿成 LaTeX、编译成书（A5）**，并配套**封面／包封／宣传页**与**在线发布**的完整工具链。

> **本仓库分三层，权利边界各不相同：**
>
> 1. **源码与流程文档**（`crawlers/` `pipeline/` `data-tool/` `products/` `docs/`）：MIT / CC BY 4.0，随便用。
> 2. **整理成果**（`dist/` 的成品 PDF、`dataset/` 的 832 条数据）：本人整理的成果，**免费供个人欣赏、研究、自行打印**，
>    请勿商业使用；其中的**语录正文版权属《人民日报》原刊与权利人**。
> 3. **抓取原料不在本仓库**：`.db` 数据库、报纸扫描件（8.6 GB）、抓下来的版面 HTML、他人的语录数据集（总政治部 1966 年版、《资本论》摘句）
>    一律不随仓库分发；想跑全流程请自备数据源（见下文「离线试跑」）。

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

`dist/` 下是可以**直接拿去打印**的成品 PDF，字体全部嵌入（思源宋体/黑体、Fandol、Latin Modern），
不依赖本机字体，交印厂即可出片。**仅用于个人欣赏、自行打印与收藏，请勿商业使用。**

| 文件 | 页数 | 尺寸 | 用途 |
|---|---|---|---|
| `mao-quotations.pdf` | 194 | A5 148×210 | **全本**：封面四页 ＋ 正文 190 面（电子阅读／通读校样） |
| `01-interior-190p-A5.pdf` | 190 | A5 148×210 | **内文（书芯）**，双面单黑；无出血，按成品裁切 |
| `02-cover-4p-A5.pdf` | 4 | A5 148×210 | 封面四页（封一～封四），单页看样用 |
| `03-cover-4p-bleed-154x216.pdf` | 4 | 154×216 | 封面四页的**出血版**（含 3mm 出血），要单页出片时用 |
| `06-wrap-spread-311x216-bleed.pdf` | 2 | 311×216 | **包封双面拼版**：第 1 页外面（封四｜书脊｜封一），第 2 页内面（封二｜封三） |
| `06a-wrap-outside.pdf` | 1 | 311×216 | 包封**外面**单页（印厂要单面文件时给这张） |
| `06b-wrap-inside.pdf` | 1 | 311×216 | 包封**内面**单页 |

打印要点：

- 成品 A5 148×210，书脊 **9.0 mm**（按 190 面 / 内页 70g + 封面 200g 计算）；换纸需重算书脊并重出包封；
- 内文**不需要出血**（四边留白，按成品裁）；封面／包封**必须出血**，用带 `bleed` 的文件；
- 封面底色米白 `#F5F1E6`；不覆膜时注意控墨、干透再折、书脊先压痕。

直链形如 `https://github.com/Wangsutan/mao-quotations-toolchain/raw/main/dist/<文件名>`，
或在仓库页点进 `dist/` 目录逐个下载。


## 整理后的数据（dataset/）

`dataset/people-daily-quotes-832.json` —— **只含本人整理的那批**（《人民日报》刊载，832 条），
**不含**总政治部 1966 年版《毛主席语录》的 427 条、也不含《资本论》摘句（Capital I）那 100 条。

结构：

```json
{
  "name": "人民日报刊载的《毛主席语录》",
  "count": 832,
  "dateRange": ["1965-10-13", "1978-03-25"],
  "orderedBy": "firstPublished",
  "items": [
    {
      "id": "rmrb_4c0448ee",
      "text": "……（语录正文，与档案逐字节一致）",
      "firstPublished": "1965-10-13",
      "categories": ["为人民服务"]
    }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `id` | 库内标识（`rmrb_` 前缀） |
| `text` | 语录正文，与档案逐字节一致（未做任何标点/字形清洗） |
| `firstPublished` | 该文本在《人民日报》的首次刊载日期 |
| `categories` | 主题分类（33 类体系，模型＋人工补全），可直接用于筛选/检索 |

- 排序：按 `firstPublished` 升序；同一文本只收一次（以最早出现为准）。
- **与 `dist/` 的 PDF 完全同源**：数据集 = `full_export.json` 中 `collection` 为「人民日报刊载的《毛主席语录》」的 832 条；
  PDF 也是由同一份导出组稿排版。2026-12-08 实测：832 条逐条比对，**条数与首次刊载日期集合完全一致**；
  正文只在**展示层**做了归一等变换（半角标点→全角、中文引号 “”→「」、LaTeX 转义、双空格收一格），
  语料本体保持逐字节原样（`--normalize` 可关掉）。所以拿数据集做二次开发时，标点可能与 PDF 略有出入，属预期。
- 不含：总政治部 1966 年版《毛主席语录》427 条、Capital I（《资本论》摘句）100 条 —— 那些不属于本人的整理范围。
- 用法示例：`jq '.items[] | select(.categories[]=="为人民服务") | .text' dataset/people-daily-quotes-832.json`
- **权利与边界**：正文版权属《人民日报》原刊与权利人，本文件只是整理后的索引与摘录，
  供个人欣赏、研究与自己打印使用；**请勿商业使用**，并遵守当地法律法规。


## 六、已知边界（踩过的坑，文档里都有）

- 数据库导入是**破坏性**的（先 DELETE 再 INSERT），导入前必须备份；
- 重导会清空人工补的分类标签，`publish.rb` 有「标签闸」；
- 语料里的半角字符属**语料本体**，归一应在展示层做，不要回写数据库；
- LaTeX 排版：TikZ `overlay` 必须编译两遍；封面上书脊位置由成品宽度决定，改开数必须重出包封。

细节见 `docs/数据流向总览.md`、`docs/封面与宣传页渲染流程-20261207.md`。
