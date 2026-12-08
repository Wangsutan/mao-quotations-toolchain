#!/usr/bin/env bun
/**
 * 毛主席语录日历 — 服务器入口。
 *
 * 启动前请确保：
 *   1. `maozedong_quotes.db` 在项目根目录
 *   2. `sources/人民日报PDF/pdfs_extracted/` 下有 PDF 文件
 *
 * 用法：
 *   bun run src/server.ts
 *   # 或从项目根目录：
 *   cd products/calendar_mao_quotes && bun run src/server.ts
 */

import { resolve } from "path";
import { existsSync } from "fs";
import { openDb } from "./db";
import { createRouter } from "./routes";

// ── 路径配置（相对于项目根目录） ──────────────────────
const PROJECT_ROOT = resolve(import.meta.dir, "..", "..", "..");
const DB_PATH = resolve(PROJECT_ROOT, "maozedong_quotes.db");
const PDF_ROOT = resolve(
  PROJECT_ROOT,
  "sources",
  "人民日报PDF",
  "pdfs_extracted",
);

// ── 启动前校验 ──────────────────────────────────────
let startupFailed = false;
if (!existsSync(DB_PATH)) {
  console.error("❌ 数据库文件不存在: " + DB_PATH);
  startupFailed = true;
}
if (!existsSync(PDF_ROOT)) {
  console.error("❌ PDF目录不存在: " + PDF_ROOT);
  startupFailed = true;
}
if (startupFailed) {
  process.exit(1);
}

// ── 初始化 ──────────────────────────────────────────
const db = openDb(DB_PATH);
console.log("✅ 数据库连接成功: " + DB_PATH);
console.log("✅ PDF目录: " + PDF_ROOT);

const fetchHandler = createRouter(db, PDF_ROOT);

const port = 3000;

Bun.serve({
  port,
  fetch: fetchHandler,
});

console.log("");
console.log("🚀 毛主席语录日历启动成功！");
console.log("🌐 访问地址: http://localhost:" + port);
console.log("📅 默认日期: 1966年5月16日");
console.log("📖 数据范围: 1963-1979");
console.log("📰 PDF目录: " + PDF_ROOT);
console.log("");
