#!/usr/bin/env python3
"""生成 A4 宣传页（单文件 HTML，图片内嵌 base64），再用 Chromium 打印成 PDF。

2026-12-07 第 4 稿（按业主意见精简到只讲书本身）：
  · 只放封一图；不放封二、内文样张、语录样本、整理者信息
  · 时间口径统一按业主写法 1963—1979
  · 不提语录库、不提编者按
  · 删掉「纸质书」参数卡；收款码单独成一条横幅，不跟电子版说明混在一张卡里
  · 版面留白：标题—导语—图—卡片—收款条之间都有明确空隙
设计语言与书一致：米白 #F5F1E6、绛红 #8C1C13、金 #D4A94E、墨 #1A1A1A；
字体全开源：思源宋体／思源黑体／FandolKai／Latin Modern。
"""
from __future__ import annotations

import base64
import pathlib

HERE = pathlib.Path(__file__).parent


def b64(name: str) -> str:
    return "data:image/png;base64," + base64.b64encode((HERE / name).read_bytes()).decode()


COVER = b64("cover-front-1.png")
PAYQR = b64("pay-qr-clean.png")

HTML = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>人民日报专题刊载的《毛主席语录》</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  html, body {{ margin: 0; padding: 0; }}
  body {{ width: 210mm; height: 297mm; background: #f5f1e6; color: #1a1a1a; position: relative;
         font-family: "Source Han Serif CN", serif; overflow: hidden; }}

  /* ── 页眉：两道黑线 + 右侧小字 ── */
  .rule-thick {{ position: absolute; left: 15mm; right: 15mm; top: 13mm; height: 1.6mm; background: #1a1a1a; }}
  .rule-thin  {{ position: absolute; left: 15mm; right: 15mm; top: 16.4mm; height: 0.35mm; background: #1a1a1a; }}
  .mast-r {{ position: absolute; right: 15mm; top: 18.8mm; font-family: "Source Han Sans CN", sans-serif;
             font-size: 3mm; letter-spacing: .22em; color: #4a4a4a; }}

  /* ── 书名与导语 ── */
  h1 {{ position: absolute; left: 15mm; top: 24mm; margin: 0; font-weight: 700; font-size: 9.6mm;
        line-height: 1.28; letter-spacing: .04em; }}
  h1 span {{ display: block; font-size: 9.6mm; letter-spacing: .1em; color: #8c1c13; margin-top: 1.2mm; }}
  .lede {{ position: absolute; left: 15mm; right: 15mm; top: 52mm; font-size: 4.3mm; line-height: 2;
           color: #2b2b2b; }}
  .lede b {{ color: #8c1c13; }}

  /* ── 封一 ── */
  .cover {{ position: absolute; left: 15mm; top: 74mm; width: 80mm; height: 113mm;
            border: 0.35mm solid #d4a94e; box-shadow: 0 1.4mm 3.4mm rgba(0,0,0,.2); }}
  .cap {{ position: absolute; left: 15mm; top: 190mm; width: 80mm; text-align: center;
          font-family: "Source Han Sans CN", sans-serif; font-size: 2.7mm; color: #6b6b6b; letter-spacing: .06em; }}

  /* ── 右栏：这本书 + 电子版 ── */
  .side {{ position: absolute; left: 104mm; right: 15mm; top: 72mm; }}
  h2 {{ font-family: "Source Han Sans CN", sans-serif; font-size: 3.7mm; letter-spacing: .24em;
        color: #8c1c13; margin: 0 0 3.4mm; padding-bottom: 1.8mm; border-bottom: 0.25mm solid #d4a94e; }}
  ul {{ margin: 0; padding-left: 4.8mm; }}
  li {{ font-size: 3.6mm; line-height: 2.15; }}
  li b {{ color: #8c1c13; }}

  .ebook {{ position: absolute; left: 104mm; right: 15mm; top: 124mm; border: 0.3mm solid #d4a94e;
            background: #fffdf7; padding: 5mm 5.2mm; }}
  .ebook h3 {{ font-family: "Source Han Sans CN", sans-serif; font-size: 3.9mm; margin: 0 0 2.6mm;
               color: #8c1c13; letter-spacing: .12em; }}
  .ebook p {{ margin: 0 0 1.6mm; font-size: 3.4mm; line-height: 1.85; }}
  .k {{ font-family: "Source Han Sans CN", sans-serif; color: #8a6a1e; font-size: 3.1mm; }}

  /* ── 收款横幅（独立一条，只讲收款） ── */
  .pay {{ position: absolute; left: 15mm; right: 15mm; top: 208mm; height: 52mm;
          border: 0.3mm solid #d4a94e; background: #fffdf7;
          display: flex; align-items: center; gap: 10mm; padding: 0 9mm; }}
  .pay img {{ width: 40mm; height: 40mm; display: block; }}
  .pay .t {{ font-family: "Source Han Sans CN", sans-serif; font-size: 5.4mm; letter-spacing: .32em;
             color: #8c1c13; }}

  /* ── 页脚 ── */
  .foot {{ position: absolute; left: 15mm; right: 15mm; bottom: 15mm;
           font-family: "Source Han Sans CN", sans-serif; font-size: 2.8mm; line-height: 1.8; color: #6b6b6b; }}
  .bottom-rule {{ position: absolute; left: 15mm; right: 15mm; bottom: 10.5mm; height: 0.9mm; background: #1a1a1a; }}
</style></head>
<body>
  <div class="rule-thick"></div><div class="rule-thin"></div>
  <div class="mast-r">纸 质 书 · 电 子 版</div>

  <h1>人民日报专题刊载的<span>《毛主席语录》</span></h1>
  <div class="lede">
    《人民日报》1963—1979 年间刊载的、标题中含「毛主席语录」字样的报道与文章，
    整理出 <b>832 条</b>，以每条文本的首次刊载时间为序编排成书。
  </div>

  <img class="cover" src="{COVER}" alt="封面">
  <div class="cap">封一</div>

  <div class="side">
    <h2>这 本 书</h2>
    <ul>
      <li><b>832 条</b>，按首次刊载日期为序</li>
      <li>每条注明「——首次刊载于 ×××× 年 × 月 × 日」</li>
      <li>同一文本只收一次，以首次刊载为准</li>
      <li>时间跨度 <b>1963—1979 年</b></li>
    </ul>
  </div>

  <div class="ebook">
    <h3>电 子 版</h3>
    <p><span class="k">内容</span>　封一至封四 ＋ 正文，195 页</p>
    <p><span class="k">格式</span>　PDF，约 1.7 MB，矢量文字可检索</p>
  </div>

  <div class="pay">
    <img src="{PAYQR}" alt="收款二维码">
    <div class="t">扫 码 付 款</div>
  </div>

  <div class="foot">非官方整理本，仅供研究与交流。全书使用开源字体。</div>
  <div class="bottom-rule"></div>
</body></html>
"""

(HERE / "flyer-a4.html").write_text(HTML, encoding="utf-8")
print("wrote flyer-a4.html", len(HTML), "bytes")
