
import { Database } from "bun:sqlite";
import { getQuoteForDate, getQuotesForMonth } from "./db";
import { findPDF, getPDFDatesForMonth } from "./pdf";

/**
 * 构造 HTTP 路由处理器。
 *
 * @param db      只读数据库连接
 * @param pdfRoot PDF 存档根目录
 * @returns Bun.serve() 的 fetch 回调
 */
export function createRouter(db: Database, pdfRoot: string) {
  return async (req: Request): Promise<Response> => {
    const url = new URL(req.url);
    const pathname = url.pathname;

    // ── API：某月有语录的日期 ──────────────────────────
    const monthMatch = pathname.match(/^\/api\/month\/(\d{4})\/(\d{1,2})$/);
    if (monthMatch) {
      const year = parseInt(monthMatch[1]! as string, 10);
      const month = parseInt(monthMatch[2]!, 10);
      const dates = getQuotesForMonth(db, year, month);
      return json({ success: true, data: dates });
    }

    // ── API：某月有 PDF 的日期 ────────────────────────
    const pdfMonthMatch = pathname.match(
      /^\/api\/month-pdfs\/(\d{4})\/(\d{1,2})$/,
    );
    if (pdfMonthMatch) {
      const year = parseInt(pdfMonthMatch[1]!, 10);
      const month = parseInt(pdfMonthMatch[2]!, 10);
      const dates = getPDFDatesForMonth(pdfRoot, year, month);
      return json({ success: true, data: dates });
    }

    // ── API：某日语录内容 ────────────────────────────
    const quoteMatch = pathname.match(/^\/api\/quote\/(\d{4}-\d{2}-\d{2})$/);
    if (quoteMatch) {
      const dateStr = quoteMatch[1]!;
      const quotes = getQuoteForDate(db, dateStr);
      return json({ success: true, data: quotes });
    }

    // ── API：PDF 文件流 ────────────────────────────────
    const pdfMatch = pathname.match(/^\/api\/pdf\/(\d{4}-\d{2}-\d{2})$/);
    if (pdfMatch) {
      const dateStr = pdfMatch[1]!;
      const [year, month, day] = dateStr.split("-").map(Number);
      const pdfPath = findPDF(pdfRoot, year!, month!, day!);

      if (pdfPath) {
        const file = Bun.file(pdfPath);
        return new Response(file, {
          headers: {
            "Content-Type": "application/pdf",
            "Content-Disposition": `inline; filename="${dateStr}.pdf"`,
          },
        });
      }

      return json({ success: false, error: "PDF not found" }, 404);
    }

    // ── 静态文件 ──────────────────────────────────────
    const publicDir = `${import.meta.dir}/../public`;
    const filePath =
      pathname === "/" ? `${publicDir}/index.html` : `${publicDir}${pathname}`;

    const file = Bun.file(filePath);
    const exists = await file.exists();
    if (exists) {
      return new Response(file);
    }

    // ── SPA fallback：返回 index.html ─────────────────
    const fallback = Bun.file(`${publicDir}/index.html`);
    return new Response(fallback);
  };
}

/** 快捷 JSON 响应 */
function json(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
