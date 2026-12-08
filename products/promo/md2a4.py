#!/usr/bin/env python3
"""把「印刷说明」Markdown 转成 A4 排版的单文件 HTML（用 Chromium 打印成 PDF）。

2026-12-07：
  · 支持 # / ## 标题、段落、引用行、无序列表、有序列表、表格、**粗体**、`代码`
  · 有序列表连续编号（早期版本把 close_lists 放在判断之前，导致每项都另起一个 <ol>，
    渲染出来全是「1.」—— 已修）
"""
from __future__ import annotations

import html
import pathlib
import re

SRC = pathlib.Path("印刷说明-给印厂.md")
OUT = pathlib.Path("印刷说明-给印厂.html")


def inline(t: str) -> str:
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t


def convert(md: str) -> str:
    out: list[str] = []
    in_ul = in_ol = in_tbl = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol, in_tbl
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if in_tbl:
            out.append("</tbody></table>")
            in_tbl = False

    for raw in md.split("\n"):
        s = raw.rstrip()
        if not s.strip():
            close_lists()
            continue

        m = re.match(r"^(#{1,3})\s+(.*)$", s)
        if m:
            close_lists()
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            continue

        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            if not in_tbl:
                close_lists()
                out.append("<table><tbody>")
                in_tbl = True
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>")
            continue

        if s.startswith("> "):
            close_lists()
            out.append(f"<p class='note'>{inline(s[2:])}</p>")
            continue

        m = re.match(r"^\s*\d+[.、]\s*(.+)$", s)
        if m:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if in_tbl:
                out.append("</tbody></table>")
                in_tbl = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline(m.group(1))}</li>")
            continue

        if s.startswith("- "):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if in_tbl:
                out.append("</tbody></table>")
                in_tbl = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline(s[2:])}</li>")
            continue

        close_lists()
        out.append(f"<p>{inline(s)}</p>")

    close_lists()
    return "\n".join(out)


CSS = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>印刷说明（给印厂）</title><style>
 @page { size: A4; margin: 18mm 16mm; }
 * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
 body { margin:0; color:#1a1a1a; font-family:"Source Han Serif CN", serif; font-size:10.5pt; line-height:1.75; }
 h1 { font-size:19pt; margin:0 0 2mm; color:#8c1c13; letter-spacing:.06em;
      border-bottom:2.2pt solid #1a1a1a; padding-bottom:2.5mm; }
 h2 { font-size:13pt; margin:7mm 0 2.5mm; color:#8c1c13; letter-spacing:.08em;
      border-bottom:.4pt solid #d4a94e; padding-bottom:1.2mm; }
 p { margin:0 0 2mm; }
 p.note { color:#5a5a5a; font-size:9.5pt; border-left:2.4pt solid #d4a94e; padding-left:3mm; }
 ul, ol { margin:0 0 2.5mm; padding-left:6mm; }
 li { margin-bottom:1.1mm; }
 b { color:#8c1c13; }
 code { font-family:"Latin Modern Mono", monospace; font-size:9pt; background:#f2eee1; padding:0 .6mm; }
 table { width:100%; border-collapse:collapse; margin:1mm 0 4mm; font-size:9.5pt; }
 td { border-bottom:.3pt solid #cfc7b0; padding:1.6mm 2mm; vertical-align:top; }
 tr:first-child td { font-family:"Source Han Sans CN", sans-serif; color:#8a6a1e; }
</style></head><body>
"""

if __name__ == "__main__":
    body = convert(SRC.read_text(encoding="utf-8"))
    OUT.write_text(CSS + body + "\n</body></html>\n", encoding="utf-8")
    print(f"wrote {OUT.name} {OUT.stat().st_size} bytes")
