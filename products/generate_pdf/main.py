#!/usr/bin/env python3
"""
从 JSON 数据生成 LaTeX 源码，编译后得到《人民日报专题刊载的〈毛主席语录〉》PDF 书籍。

用法：
    cd products/generate_pdf
    python main.py                # 读 full_export.json，生成 selected_quotes.tex
    ruby compile.rb               # 编译为 PDF（需要 LaTeX 发行版）
    xelatex selected_quotes.tex   # 或者直接手动编译

数据源（默认 full_export.json）可以用 -i 指定，例如直接从 ① 语录数据工具导出的最新版：
    python -m db_io --mode export --output /tmp/new.json      # 在 ① 目录里导出
    python main.py -i /tmp/new.json                            # 以它为源重组 tex

所有路径都可以用命令行参数或环境变量覆盖，脚本内不写死任何绝对路径：
    QUOTES_JSON / TEX_OUTPUT / QUOTES_COLLECTION / EDITOR_NOTE / TEX_DATE

关于 `categories`（主题分类）：**有意不用在本书里**（2026-09-23 用户决定）。
本书按「首次刊载日期」排序、逐条排下来，不做主题编排；分类服务的是筛选/检索类消费方
（条幅的筛选面板、APP）。要按主题编书是另一个产品，不要顺手改这里。
"""

import argparse
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

# ── 默认文件名（都相对于脚本所在目录；可用 CLI/环境变量覆盖） ──
SELF_DIR = Path(__file__).resolve().parent
EDITOR_NOTE_FILE = os.environ.get("EDITOR_NOTE", "编者按.md")
QUOTES_JSON_FILE = os.environ.get("QUOTES_JSON", "full_export.json")
OUTPUT_TEX_FILE = os.environ.get("TEX_OUTPUT", "selected_quotes.tex")
TARGET_COLLECTION = os.environ.get("QUOTES_COLLECTION", "人民日报刊载的《毛主席语录》")
FONTS_DIR = os.environ.get("FONTS_DIR", "fonts")
# 展示层字格归一模式：off / punctuation / full（见 normalize_display_text 的说明）
NORMALIZE_MODE = os.environ.get("NORMALIZE", "punctuation")
PORTRAIT_PNG = os.environ.get("PORTRAIT_PNG", "mao.png")
PORTRAIT_JPG = os.environ.get("PORTRAIT_JPG", "mao.jpg")
LINBIAO_JPEG = os.environ.get("LINBIAO_JPEG", "linbiao.jpeg")


def _resolve(path_like: str | Path) -> Path:
    """相对路径一律按脚本目录解析（生成 tex 时会 cd 到脚本目录编译）。"""
    p = Path(path_like)
    return p if p.is_absolute() else SELF_DIR / p


def convert_bold_to_heiti(text: str) -> str:
    r"""将 Markdown 粗体 **文本** 转为 LaTeX 黑体 {\heiti 文本}。"""
    return re.sub(r"\*\*(.+?)\*\*", r"{\\heiti \1}", text)


def escape_latex_plain(text: str) -> str:
    """转义 LaTeX 特殊字符（不转义反斜杠和大括号，由后续处理负责）。"""
    for ch in ["&", "%", "$", "#", "_"]:
        text = text.replace(ch, "\\" + ch)
    text = text.replace("^", "\\^{}")
    text = text.replace("~", "\\textasciitilde{}")
    return text


def convert_chinese_quotes(text: str) -> str:
    """将中文西式引号 "" 转为直角引号 「」。"""
    text = text.replace(chr(0x201c), chr(0x300c)).replace(chr(0x201d), chr(0x300d))
    return text


# ── 展示层「字格」归一（与 mao-banner/frontend/src/cell-grid.ts 同一套规矩）──
#
# 背景：语料里混着半角字符（半角逗号 5、ASCII 数字 18、半角空格 16、中点/着重号 6），
# 它们的步进只有 0.22~0.6 em，夹在一列汉字里那一格就塌下去 —— 用户最初报的
# 「有的逗号跟别的不一样」就是它。**语料本身保持逐字节原样**（源数据层不动，
# 2026-09-24 决定；历史上那次在库里清洗已被裁定回退），归一由每个消费方的展示层负责：
#   · 竖排条幅（mao-banner）→ 全角格，含数字（每格必须正好 1em）
#   · 横排印刷（本书 PDF）→ 标点 + 间隔号 + 空格归一，**数字保持西文**（横排的规范写法）
# 规矩的三条空格判据与 cell-grid.ts 一致：连排≥2 收成一个；孤立且两侧都不是 ASCII
# 数字的删掉（原件痕迹）；紧挨 ASCII 数字的保留（西文数字与正文的间隔）。
HALFWIDTH_TO_FULLWIDTH = {
    ",": "\uff0c",       # ,  → ，
    ":": "\uff1a",       # :  → ：
    ";": "\uff1b",       # ;  → ；
    "!": "\uff01",       # !  → ！
    "?": "\uff1f",       # ?  → ？
    "(": "\uff08",       # (  → （
    ")": "\uff09",       # )  → ）
    "\u00b7": "\u30fb",  # 中点 ·    → 间隔号 ・
    "\u2022": "\u30fb",  # 着重号 •  → 间隔号 ・
}
FULLWIDTH_DIGITS = {chr(0x30 + i): chr(0xFF10 + i) for i in range(10)}
IDEOGRAPHIC_SPACE = "\u3000"
# 刻意不映射（理由同 cell-grid.ts）：. 可能是小数点/缩写点；— 的 0.89em 是设计；ASCII 字母保持原样
NORMALIZE_MODES = ("off", "punctuation", "full")


def normalize_display_text(text: str, mode: str = "punctuation") -> str:
    """把展示用的半角字符按字格规矩归一（不改语料，只改这一层的输出）。

    mode = "off"          原样输出（与语料逐字节一致）
           "punctuation"  标点 + 间隔号 + 空格归一，数字保持西文（横排推荐）
           "full"         连数字也转全角（竖排条幅那套，每格正好 1em）
    """
    if not text or mode == "off":
        return text
    if mode not in NORMALIZE_MODES:
        raise ValueError(f"未知的 normalize 模式：{mode}")

    mapping = dict(HALFWIDTH_TO_FULLWIDTH)
    if mode == "full":
        mapping.update(FULLWIDTH_DIGITS)

    chars = list(text)
    n = len(chars)
    out: list[str] = []
    i = 0
    while i < n:
        ch = chars[i]
        if ch == " ":
            run = 0
            while i + run < n and chars[i + run] == " ":
                run += 1
            if run >= 2:
                out.append(IDEOGRAPHIC_SPACE)  # 作者有意留的空当：收成一个全角格
            else:
                before = chars[i - 1] if i > 0 else ""
                after = chars[i + run] if i + run < n else ""
                if before.isascii() and before.isdigit() or after.isascii() and after.isdigit():
                    # 紧挨西文数字：是序号与正文的间隔，保留一个
                    out.append(IDEOGRAPHIC_SPACE if mode == "full" else " ")
                # 否则是原件痕迹，删掉
            i += run
            continue
        out.append(mapping.get(ch, ch))
        i += 1
    return "".join(out)


def process_paragraph(p: str) -> str:
    """处理段落：先转中文引号，再处理 Markdown 粗体，再转义 LaTeX 字符。"""
    return escape_latex_plain(convert_bold_to_heiti(convert_chinese_quotes(p)))


def _load_editor_note(file_path: str | Path) -> list[str]:
    """读取编者按 Markdown，返回 LaTeX 段落列表。"""
    path = _resolve(file_path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
    except FileNotFoundError:
        print(f"警告：未找到 {path}，将跳过编者按部分。")
        return []

    if not raw:
        return []

    lines: list[str] = []
    paragraphs = [p.strip() for p in raw.split("\n\n") if p.strip()]
    for p in paragraphs:
        lines.append(
            r"{\songti \normalsize \hspace*{2em}" + process_paragraph(p) + r" \par}"
        )
    lines.append(r"\vspace{0.5cm}")
    lines.append(r"{\hfill \kaishu \normalsize 王苏谈 \par}")
    return lines


def _load_quotes(
    file_path: str | Path, collection: str, tie_break: str = "none"
) -> list[dict[str, Any]]:
    """加载语录 JSON，过滤出目标 collection，按日期排序。

    同一天刊载多条时（832 条里有 58 条属于这种情况），它们的相对顺序默认沿用数据文件
    里的顺序（即 DB 行序）。想完全可复现，用 --tie-break=text|id 给并列加次级键。
    """
    path = _resolve(file_path)
    if not path.exists():
        raise SystemExit(f"错误：找不到数据源 {path}（用 -i/--input 指定）")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    quotes = [
        q for q in data["quotes"] if collection in q.get("collections", [])
    ]
    quotes.sort(key=lambda x: x.get("createdAt") or "")
    if tie_break in ("text", "id"):
        quotes.sort(key=lambda x: (x.get("createdAt") or "", x.get(tie_break) or ""))
    return quotes


def _build_latex(
    quotes: list[dict[str, Any]], editor_note: list[str], tex_date: str | None = None
) -> list[str]:
    """构造完整的 LaTeX 文档。"""
    lines: list[str] = []
    L = lines.append  # 快捷引用，简化重复的 lines.append()
    fonts = FONTS_DIR.rstrip("/") + "/"  # 字体目录（相对编译目录，可用 FONTS_DIR 覆盖）
    date = tex_date if tex_date else r"\today"

    # ── 导言区 ──
    L(r"\documentclass[12pt]{article}")
    L(r"\usepackage[UTF8]{ctex}")
    L(rf"\setCJKmainfont{{SourceHanSerifCN-Regular.otf}}[Path={fonts},BoldFont=SourceHanSerifCN-Bold.otf,ItalicFont=SourceHanSerifCN-Regular.otf]")
    L(rf"\setCJKsansfont{{SourceHanSansCN-Regular.otf}}[Path={fonts},BoldFont=SourceHanSansCN-Bold.otf]")
    L(r"\setCJKmonofont{FandolFang-Regular.otf}")
    L(rf"\setCJKfamilyfont{{zhsong}}{{SourceHanSerifCN-Regular.otf}}[Path={fonts},BoldFont=SourceHanSerifCN-Bold.otf]")
    L(rf"\setCJKfamilyfont{{zhhei}}{{SourceHanSansCN-Regular.otf}}[Path={fonts},BoldFont=SourceHanSansCN-Bold.otf]")
    L(r"\setCJKfamilyfont{zhfs}{FandolFang-Regular.otf}")
    L(r"\setCJKfamilyfont{zhkai}{FandolKai-Regular.otf}")
    L(r"\usepackage{geometry}")
    L(r"\geometry{a5paper, margin=2cm}")
    L(r"\usepackage{indentfirst}")
    L(r"\setlength{\parindent}{2em}")
    L(r"\usepackage{graphicx}")
    L(r"\usepackage{xcolor}")
    L(r"\usepackage{url}")
    L(r"\usepackage{xurl}")
    L(r"\begin{document}")
    L(r"\renewcommand{\footnotesize}{\kaishu\selectfont}")

    # ── 标题页 ──
    L(r"\begin{titlepage}")
    L(r"\centering")
    L(r"\vspace*{2cm}")
    L(r"{\heiti \Huge 人民日报专题刊载的 \par}")
    L(r"{\heiti \Huge 《毛主席语录》 \par}")
    L(r"\vspace{0.5cm}")
    L(r"\includegraphics[width=0.5\textwidth]{" + PORTRAIT_PNG + r"} \par")
    L(r"\vspace{0.5cm}")
    L(r"{\kaishu \large 王苏谈 整理 \par}")
    L(r"\vspace{2cm}")
    L(r"{\fangsong \large " + date + r" \par}")
    L(r"\end{titlepage}")

    # ── 红色大字页 ──
    L(r"\newpage\thispagestyle{empty}\vspace*{2cm}")
    L(r"\begin{center}")
    L(r"{\heiti \Huge \textcolor{red}{全世界无产者，团结起来！} \par}")
    L(r"\end{center}\newpage")

    # ── 标准像页 ──
    L(r"\thispagestyle{empty}\vspace*{\fill}")
    L(r"\begin{center}")
    L(r"\includegraphics[width=0.6\textwidth]{" + PORTRAIT_JPG + r"} \par")
    L(r"\vspace{1cm}")
    L(r"{\heiti \Large 伟大导师 \quad 伟大领袖 \par}")
    L(r"{\heiti \Large 伟大统帅 \quad 伟大舵手 \par}")
    L(r"{\heiti \LARGE 毛主席万岁万岁万万岁！ \par}")
    L(r"\end{center}\vspace*{\fill}\newpage")

    # ── 林彪题词页 ──
    L(r"\thispagestyle{empty}\vspace*{2cm}")
    L(r"\begin{center}")
    L(r"\includegraphics[width=0.6\textwidth]{" + LINBIAO_JPEG + r"} \par")
    L(r"\vspace{1cm}")
    L(r"\end{center}")
    L(r"\begingroup\setlength{\parindent}{2em}\small")
    L(
        r"读毛主席的书 \hspace{1em} 听毛主席的话 \hspace{1em} "
        r"照毛主席的指示办事 \par"
    )
    L(r"{\hfill \kaishu 林彪 \par}")
    L(r"\endgroup\newpage")

    # ── 编者按 ──
    if editor_note:
        L(r"\pagestyle{empty}")
        L(r"\begin{center}{\heiti \Large 编者按 \par}\end{center}")
        L(r"\vspace{0.5cm}\sloppy")
        lines.extend(editor_note)
        L(r"\fussy\newpage")

    # ── 正文 ──
    L(r"\clearpage")
    L(r"\setcounter{page}{1}")
    L(r"\pagestyle{plain}")

    for q in quotes:
        text = q.get("text", "").strip()
        if not text:
            continue

        created = q.get("createdAt", "")
        source: str
        if created:
            try:
                dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                source = f"首次刊载于{dt.year}年{dt.month}月{dt.day}日"
            except ValueError:
                source = created
        else:
            source = q.get("source", "").strip()

        text = normalize_display_text(text, NORMALIZE_MODE)
        source = normalize_display_text(source, NORMALIZE_MODE)
        text = convert_chinese_quotes(text)
        for ch in ["\\", "&", "%", "$", "#", "_", "{", "}"]:
            text = text.replace(ch, "\\" + ch)
            source = source.replace(ch, "\\" + ch)

        L(r"{\songti \large " + text + r" \par}")
        L(r"{\hfill \fangsong \small ——" + source + r" \par}")
        L(r"\vspace{1\baselineskip}")

    L(r"\clearpage\thispagestyle{plain}")
    L(r"\end{document}")
    return lines


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """命令行参数（默认值与原来的写死值一致，行为向后兼容）。"""
    parser = argparse.ArgumentParser(
        description="从语录 JSON 生成《人民日报专题刊载的〈毛主席语录〉》LaTeX 源码",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-i", "--input", default=QUOTES_JSON_FILE,
        help="数据源 JSON（相对路径按脚本所在目录解析）",
    )
    parser.add_argument("-o", "--output", default=OUTPUT_TEX_FILE, help="输出的 .tex 文件")
    parser.add_argument(
        "-c", "--collection", default=TARGET_COLLECTION, help="只收录这个 collection 的语录"
    )
    parser.add_argument(
        "--tie-break", choices=["none", "text", "id"], default=os.environ.get("TIE_BREAK", "none"),
        help="同一天多条时的次级排序键（none=沿用数据文件顺序）",
    )
    parser.add_argument("--editor-note", default=EDITOR_NOTE_FILE, help="编者按 Markdown")
    parser.add_argument(
        "--date", default=os.environ.get("TEX_DATE") or None,
        help="封面日期（LaTeX 代码，默认 \\today）",
    )
    parser.add_argument(
        "--normalize", choices=list(NORMALIZE_MODES),
        default=os.environ.get("NORMALIZE", NORMALIZE_MODE),
        help="展示层字格归一：off=语料原样；punctuation=标点/间隔号/空格归一（数字保持西文）；full=连数字也全角",
    )
    parser.add_argument("--fonts-dir", default=FONTS_DIR, help="字体目录（写在 tex 里）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """入口：读取数据 → 生成 LaTeX → 写入文件。"""
    args = parse_args(argv)

    global FONTS_DIR, NORMALIZE_MODE
    FONTS_DIR = args.fonts_dir
    NORMALIZE_MODE = args.normalize

    editor_note = _load_editor_note(args.editor_note)
    quotes = _load_quotes(args.input, args.collection, args.tie_break)
    latex = _build_latex(quotes, editor_note, args.date)

    output_path = _resolve(args.output)
    output_path.write_text("\n".join(latex), encoding="utf-8")

    src = _resolve(args.input)
    print(f"数据源: {src}")
    print(f"已生成 {output_path}，共 {len(quotes)} 条语录（collection={args.collection}）。")


if __name__ == "__main__":
    main()
