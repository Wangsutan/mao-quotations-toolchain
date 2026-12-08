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
- 书脊文字「人民日报刊载的︽毛主席语录︾」竖排单字直立，字距 6.5mm；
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
已按业主决定（只改封面、方案一）**只改封一首列**补「专题」；**书脊保持 14 字原样**（业主 2026-12-08 明确）。书名不加书名号（竖排题签体例）。
- 封一首列现为「︽人民日报︾专题刊载的」＋「毛主席语录」；书脊 16 字「人民日报专题刊载的︽毛主席语录︾」
- ⚠️ 「专题」必须紧跟「人民日报」之后、在「刊载」之前；2026-12-08 首次改错成「人民日报刊载的专题」，已修正
- 封一第二个书名号 ︾ 与前后字按 5.8mm 节奏排，实测墨迹空隙 1.86/2.03mm，与其它字距（1.86–2.20）一致
- 尺寸未变：311×216（含 3mm 出血），书脊 9.0mm
