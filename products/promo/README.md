# 封面、包封、宣传页（源文件）

2026-12-07。成品在网盘 `Share/毛主席语录-成书-20261207/`，这里只放**可重跑的源文件**。

| 文件 | 作用 | 编译/运行 |
|---|---|---|
| `coverD.tex` | 封一～封四（A5 各一页） | `xelatex coverD.tex` 跑两遍（tikz overlay 需要第二遍定位） |
| `coverWrap.tex` | 包封：外面＝封四｜书脊｜封一，内面＝封二｜封三；**311×216 含 3mm 出血，书脊 9.0mm**（内页 70g＋封面 200g，190 面） | 同上；改书脊只需把 `160.5mm` 与页面宽 `311.5mm` 按新书脊重算 |
| `build_flyer.py` | 生成 A4 宣传页 HTML（图片内嵌 base64） | 需要同目录有 `cover-front-1.png` 与 `pay-qr-clean.png`（收款码从网盘取，**不入库**），然后 `python3 build_flyer.py` |
| `md2a4.py` | 把「印刷说明」Markdown 转 A4 排版 HTML | `python3 md2a4.py` |
| `cover-front-1.png` | 封一 300 dpi 渲染图，宣传页用 | 由 `pdftoppm -r 300 -f 1 -l 1 fengmian-a5.pdf` 生成 |

打印成 PDF（在 .88 上）：

```bash
CHROME=$HOME/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome
$CHROME --headless=new --disable-gpu --no-sandbox --no-pdf-header-footer \
  --print-to-pdf=out.pdf "file://$PWD/out.html"
```

## 关键参数（改之前先读）

- 封面字体**全开源**：思源宋体／思源黑体（OFL）、FandolKai／FandolFang（免费）、Latin Modern。
  `楷体_GB2312`、`simfang.ttf` 已不再引用（书里也已换成 Fandol）。
- 书脊文字「人民日报专题刊载的︽毛主席语录︾」（16 个字形）竖排单字直立，字距 6.5mm；
  ︽ 单独放大到 20pt 并定位，使它与「的」「毛」的空隙相等（3.30 / 3.22mm）。
- 书脊宽度按 **190 面 / 内页 70g / 封面 200g** 算 9.0mm（95 张×0.09≈8.55＋封面两面≈0.35）。
  改书脊：`paperwidth=311mm`、封一原点 `160mm`、书脊中线 `155.5mm` 三处同步改（= 3+148+书脊）。
- 宣传页：只放封一；不放封二／内文样张／语录样本／整理者信息；不放下载链接，
  收款码单独一条横幅（`pay-qr-clean.png` 是从业主收款码里按二维码模块区裁出、四周补 4 模块静区的干净版）。

## 电子版发布（阿里云 ECS）

| 文件 | 说明 |
|---|---|
| `serve_download.py` | 只读白名单下载服务（标准库，无依赖；只认 `/mao-quotations.pdf`、`/mao-flyer.pdf`，不列目录，支持 Range，`/size` 返回大小与 SHA256） |
| `mao-download.service` | systemd 单元：`User=ecs-user` + `AmbientCapabilities=CAP_NET_BIND_SERVICE` 绑 80 端口 |

部署（本机 → `.88` → ECS，`.55` 直连 ECS 无公钥）：

```bash
cat serve_download.py | ssh ecs-user@<YOUR-ECS-IP> 'cat > ~/mao-serve/serve_download.py'
cat 合订版.pdf        | ssh ecs-user@<YOUR-ECS-IP> 'cat > ~/mao-download/mao-quotations.pdf'
ssh ecs-user@<YOUR-ECS-IP> 'printf 194 > ~/mao-download/pages.txt'
# 单元文件：sudo install -m 644 mao-download.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now mao-download
```

- 端口现状：80 空闲且安全组放行；**8080=lan_monitor_agent、5000、8090 已被占，不要动**。
- 换版：覆盖 `~/mao-download/*.pdf` 即可（每次请求现读，不必重启）。
- 停用/摘除：`sudo systemctl disable --now mao-download.service && sudo rm /etc/systemd/system/mao-download.service && sudo systemctl daemon-reload`。

## 当前状态（2026-12-07 阶段性收工）

- **内文** `01-正文版-190页-定本.pdf`（`c5697be5`）可用；**合订版** 194 页（`9a30845a`）已发布。
- **包封 `06/06a/06b` 已作废**：印厂只能出 **140×206**，包封须重做为 **289×206（含出血 295×212）**，
  面板内容按 `140/148 = 0.94595` 等比缩放并垂直居中，书脊中线 x=147.5mm，书脊宽仍 9.0mm。
- `印刷说明-给印厂.pdf` 仍是 A5 口径，需与包封一起改。
- 详见 `docs/封面与宣传页渲染流程-20261207.md` §9。

## 2026-12-08 封面标题统一

封面原先写作「︽人民日报︾刊载的」，比内页标题「人民日报**专题**刊载的《毛主席语录》」少「专题」二字。
已按业主决定（只改封面、方案一）补「专题」：**封一首列与书脊都补上**（2026-12-10 统一说法，见下一节）。书名不加书名号（竖排题签体例）。
- 封一首列现为「︽人民日报︾专题刊载的」＋「毛主席语录」；书脊 16 个字形「人民日报专题刊载的︽毛主席语录︾」
- ⚠️ 「专题」必须紧跟「人民日报」之后、在「刊载」之前；2026-12-08 首次改错成「人民日报刊载的专题」，已修正
- 封一第二个书名号 ︾ 与前后字按 5.8mm 节奏排，实测墨迹空隙 1.86/2.03mm，与其它字距（1.86–2.20）一致
- 尺寸未变：311×216（含 3mm 出血），书脊 9.0mm

## 2026-12-09 补齐 A5 四页封面（封一）的「专题」，重出 02/03/全本

**问题**：2026-12-08 那次只改了**包封**（`coverWrap.tex` → `06` 系列），
**A5 四页封面 `coverD.tex` 没改**——业主指示「按旧版放上去」时，`02`/`03`/全本被还原成旧版封面，
于是发布给读者的成品里，封一仍写作「︽人民日报︾刊载的」，比内页标题少「专题」二字。
`pdftotext` 旧版封一竖向字序为 `︽ 人民日报 ︾ 刊载的`（9 个字形簇），可作复核判据。

**修法（只动封一首列，与 `coverWrap.tex` 封一同款坐标）**：
`coverD.tex` 封一小字竖列 `{刊,载,的}` → `{专,题,刊,载,的}`，起点仍是 `157.27mm`、节奏仍是 `5.8mm`；
「专题」落在「人民日报」之后、「刊载」之前。

**重出**：

```bash
# 构建目录需要 fonts/（指向 ~/.fonts/mao-flyer、系统思源黑体、texlive 的 FandolFang）
xelatex coverD.tex && xelatex coverD.tex                       # → 02-cover-4p-A5.pdf（A5×4）
sed -e 's|{a5paper, margin=0pt}|{paperwidth=154mm,paperheight=216mm, margin=0pt}|' \
    -e 's|\\def\\bleedX{0mm}\\def\\bleedY{0mm}|\\def\\bleedX{3mm}\\def\\bleedY{3mm}|' \
    coverD.tex > coverD-bleed.tex && xelatex coverD-bleed.tex && xelatex coverD-bleed.tex
qpdf --empty --pages coverD.pdf 1-2 01-interior-190p-A5.pdf 1-190 coverD.pdf 3-4 -- mao-quotations.pdf
```

| 成品 | 旧 md5 | 新 md5 | 页数 |
|---|---|---|---|
| `02-cover-4p-A5.pdf` | `8582842e…`（缺「专题」） | `7baf1c38d22a21da7438056e5b08357f` | 4 |
| `03-cover-4p-bleed-154x216.pdf` | `f1bf5126…`（缺「专题」） | `815139e11e4692731a46d02545ef6c8a` | 4（154×216） |
| `mao-quotations.pdf` | `9a30845a…`（缺「专题」） | `a3ad5852c13cf9ef3fe9da982bb85dd0` | 194 |
| `01-interior-190p-A5.pdf` | 未变 | `c5697be5d3ab3ee9196678708e51854e` | 190 |

**核验（实测）**：`pdftotext -bbox` 按列聚类，封一竖向字序 = `︽人民日报︾专题刊载的`；
300 dpi 渲图量金色墨迹：11 个字形簇，字间空隙 1.95–2.29mm，与既有节奏（1.86–2.20）一致，
末字「的」下缘距面板底 30mm，未越金框；`Missing character` 0；字体全部嵌入。

**未动**：`coverWrap.tex` 与 `06` 系列（封一与书脊本来就含「专题」，本次复核字序为
`人民日报专题刊载的︽毛主席语录︾`，正确）。

> **2026-12-10 说法统一**：上一节（2026-12-08）同时写着「书脊保持 14 字原样」与「书脊 16 字」，自相矛盾。
> 现按现状统一：**书脊含「专题」，共 16 个字形——人民日报专题刊载的︽毛主席语录︾**（9 字＋︽＋5 字＋︾），
> 与封一、内页标题一致；「14 字原样」那句作废。实测（`06a` 300dpi 墨迹行）：16 个字形簇，字间空隙 2.80–3.47mm。

## 2026-12-10 封三邮箱：源码是占位符，构建时必须注入真邮箱

**事故**：`dist/02`/`03`/`mao-quotations.pdf` 用本目录源码重编后，封三的
「邮箱：wangsutan@163.com」变成了「邮箱：`<your-email>@example.com`」——因为
**开源导出时把邮箱脱敏成了占位符**（初版提交 `6a0087f` 就是这样入库的），而既有成品 PDF
是脱敏之前编出来的。用源码重编，就把占位符印进了成品。

**规矩**（两个源文件同理：`coverD.tex` 封三、`coverWrap.tex` 封三）：

```bash
# 构建前把占位符换成真实邮箱，再编译；源码保持脱敏入库
sed 's|<your-email>@example.com|wangsutan@163.com|' coverD.tex > /tmp/coverD.build.tex
xelatex /tmp/coverD.build.tex && xelatex /tmp/coverD.build.tex
```

**验收判据**（每次重出成品必跑）：

```bash
pdftotext -f 3 -l 3 02-cover-4p-A5.pdf -   | grep 邮箱    # 期望 wangsutan@163.com
pdftotext -f 193 -l 193 mao-quotations.pdf - | grep 邮箱  # 全本封三在 p193（2＋190＋2）
pdftotext 06b-wrap-inside.pdf -            | grep 邮箱    # 包封内面
```

`grep -c example.com` 在 `dist/` 下任何成品里都应为 0——**重编后先跑这条再交付**。

| 版本 | 封三邮箱 | md5 |
|---|---|---|
| 已发布旧版 `caccd43` | `wangsutan@163.com` ✓ | 全本 `9a30845a…` |
| 我用源码重编的坏版 `23fea42` | `<your-email>@example.com` ✗ | 全本 `a3ad5852…` |
| 本版修复（注入真邮箱） | `wangsutan@163.com` ✓ | 全本 `4e7fabac…`、`02` `40e3b5c7…`、`03` `1a5378c0…` |
