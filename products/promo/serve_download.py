#!/usr/bin/env python3
"""只读下载服务：仅对外提供白名单文件，不做目录列举。

用途：在阿里云 ECS 上把《人民日报专题刊载的〈毛主席语录〉》全本 PDF 发出去。
设计取舍：只用标准库、只认白名单、不带目录索引、支持 Range（断点续传）。
"""
from __future__ import annotations

import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlsplit

ROOT = os.environ.get("DL_ROOT", "/home/ecs-user/mao-download")
PORT = int(os.environ.get("DL_PORT", "80"))

# 白名单：URL 路径 -> (磁盘文件名, 下载时显示的文件名)
FILES = {
    "/mao-quotations.pdf": ("mao-quotations.pdf", "人民日报专题刊载的《毛主席语录》（全本·封面+正文）.pdf"),
    "/mao-flyer.pdf": ("mao-flyer.pdf", "毛主席语录-宣传页-A4.pdf"),
}
INDEX = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>人民日报专题刊载的《毛主席语录》——全本电子版</title>
<style>
 body{margin:0;background:#f5f1e6;color:#1a1a1a;font:16px/1.9 "Songti SC",serif}
 .wrap{max-width:640px;margin:0 auto;padding:48px 24px}
 h1{font-size:26px;color:#8c1c13;letter-spacing:.06em;margin:0 0 6px}
 .sub{color:#6b6b6b;font-size:14px;margin-bottom:28px}
 .card{background:#fff;border:1px solid #d4b46a;border-radius:2px;padding:28px}
 a.dl{display:inline-block;margin-top:8px;padding:14px 28px;background:#8c1c13;color:#ebd9a8;
      text-decoration:none;letter-spacing:.16em;font-size:17px;border:1px solid #d4a94e}
 .meta{margin-top:22px;font-size:13px;color:#6b6b6b;word-break:break-all}
 .foot{margin-top:26px;font-size:12px;color:#8a8a8a}
</style>
<div class="wrap">
 <h1>人民日报专题刊载的《毛主席语录》</h1>
 <div class="sub">全本电子版 · 封面＋正文 · 195 页</div>
 <div class="card">
  <a class="dl" href="/mao-quotations.pdf">下 载 全 本</a>
  <a class="dl" href="/mao-flyer.pdf" style="margin-left:10px;background:#fff;color:#8c1c13">下 载 宣 传 页</a>
  <div class="meta" id="m"></div>
 </div>
 <div class="foot">本页仅提供该 PDF 的下载，不提供目录浏览。</div>
</div>
<script>
fetch('/size').then(r=>r.json()).then(d=>{document.getElementById('m').textContent=
 '大小 '+(d.size/1048576).toFixed(2)+' MB · 页数 '+d.pages+' · SHA256 '+d.sha256;});
</script>
</html>"""


def sha256_of(path: str) -> str:
    import hashlib

    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Handler(BaseHTTPRequestHandler):
    server_version = "mao-download/1"
    protocol_version = "HTTP/1.1"

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:  # noqa: C901
        path = unquote(urlsplit(self.path).path)
        if path in ("/", "/index.html"):
            self._send(200, INDEX.encode(), "text/html; charset=utf-8")
            return
        if path == "/size":
            disk = os.path.join(ROOT, "mao-quotations.pdf")
            if not os.path.exists(disk):
                self._send(404, b"not found", "text/plain")
                return
            pages = 0
            for name in ("pages.txt",):
                p = os.path.join(ROOT, name)
                if os.path.exists(p):
                    pages = int(open(p).read().strip() or 0)
            body = ('{"size":%d,"pages":%d,"sha256":"%s"}'
                    % (os.path.getsize(disk), pages, sha256_of(disk))).encode()
            self._send(200, body, "application/json")
            return
        entry = FILES.get(path)
        if not entry:
            self._send(404, b"not found", "text/plain")
            return
        disk = os.path.join(ROOT, entry[0])
        if not os.path.exists(disk):
            self._send(404, b"file missing", "text/plain")
            return
        size = os.path.getsize(disk)
        disp = "attachment; filename=mao-quotations.pdf; filename*=UTF-8''%s" % (
            quote(entry[1], safe=""))
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)$", rng.strip())
            if m:
                start = int(m.group(1) or 0)
                end = int(m.group(2) or size - 1)
                end = min(end, size - 1)
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Content-Length", str(end - start + 1))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Disposition", disp)
                self.end_headers()
                with open(disk, "rb") as fp:
                    fp.seek(start)
                    remain = end - start + 1
                    while remain > 0:
                        chunk = fp.read(min(1 << 20, remain))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remain -= len(chunk)
                return
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(size))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Disposition", disp)
        self.end_headers()
        with open(disk, "rb") as fp:
            for chunk in iter(lambda: fp.read(1 << 20), b""):
                self.wfile.write(chunk)

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    os.makedirs(ROOT, exist_ok=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
