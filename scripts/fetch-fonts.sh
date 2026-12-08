#!/usr/bin/env bash
# 取本工程需要的开源中文字体到 products/generate_pdf/fonts/
#  - 思源宋体 / 黑体（Source Han，OFL）：从 Adobe 官方仓库取 CN 子集
#  - 楷体 / 仿宋：用 TeX Live 自带的 Fandol（免费），无需下载
set -euo pipefail
DEST="$(cd "$(dirname "$0")/.." && pwd)/products/generate_pdf/fonts"
mkdir -p "$DEST"
BASE="https://github.com/adobe-fonts/source-han-serif/raw/release/SubsetOTF/CN"
for f in SourceHanSerifCN-Regular.otf SourceHanSerifCN-Bold.otf; do
  [ -f "$DEST/$f" ] || curl -fL --retry 3 -o "$DEST/$f" "$BASE/$f"
done
BASE2="https://github.com/adobe-fonts/source-han-sans/raw/release/SubsetOTF/CN"
for f in SourceHanSansCN-Regular.otf SourceHanSansCN-Bold.otf; do
  [ -f "$DEST/$f" ] || curl -fL --retry 3 -o "$DEST/$f" "$BASE2/$f"
done
echo "字体就绪：$(ls -1 "$DEST" | wc -l) 个文件（楷体/仿宋由 TeX Live 的 Fandol 提供）"
