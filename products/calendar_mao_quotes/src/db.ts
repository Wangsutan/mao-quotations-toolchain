import { Database } from "bun:sqlite";
import type { Article } from "./types";

/**
 * 打开只读数据库连接。
 * DB_PATH 在 server.ts 中定义并通过工厂函数注入。
 */
export function openDb(dbPath: string): Database {
  const db = new Database(dbPath, { readonly: true });
  return db;
}

/** 查询指定日期的语录文章 */
export function getQuoteForDate(db: Database, dateStr: string): Article[] {
  const stmt = db.prepare(`
    SELECT date, edition, title, content, url
    FROM articles
    WHERE date = ?
      AND title LIKE '%毛主席语录%'
    ORDER BY edition
  `);
  return stmt.all(dateStr) as Article[];
}

/**
 * 查询指定月份内有语录的日期列表。
 * 返回去重后的日期字符串数组（升序）。
 */
export function getQuotesForMonth(
  db: Database,
  year: number,
  month: number,
): string[] {
  const start = `${year}-${String(month).padStart(2, "0")}-01`;
  const end =
    month === 12
      ? `${year + 1}-01-01`
      : `${year}-${String(month + 1).padStart(2, "0")}-01`;

  const stmt = db.prepare(`
    SELECT DISTINCT date
    FROM articles
    WHERE date >= ? AND date < ?
      AND title LIKE '%毛主席语录%'
    ORDER BY date
  `);
  const rows = stmt.all(start, end) as { date: string }[];
  return rows.map((r) => r.date);
}
