import { existsSync, readdirSync } from "fs";
import { join } from "path";

/**
 * 在本地 PDF 存档目录中查找指定日期的报纸文件。
 *
 * 搜索策略：
 * 1. 精确匹配 ``YYYYMMDD.pdf``
 * 2. 文件名包含日期字符串且以 .pdf 结尾（排除 -ITCN 副本）
 */
export function findPDF(
  pdfRoot: string,
  year: number,
  month: number,
  day: number,
): string | null {
  const y = String(year);
  const m = String(month).padStart(2, "0");
  const d = String(day).padStart(2, "0");
  const dateStr = `${y}${m}${d}`;
  const yearDir = join(pdfRoot, y);

  if (!existsSync(yearDir)) return null;

  // 精确匹配
  const exactPath = join(yearDir, `${dateStr}.pdf`);
  if (existsSync(exactPath)) return exactPath;

  // 模糊匹配（文件名可能包含额外信息）
  try {
    const files = readdirSync(yearDir);
    const matched = files.find(
      (f) => f.includes(dateStr) && f.endsWith(".pdf") && !f.includes("-ITCN"),
    );
    return matched ? join(yearDir, matched) : null;
  } catch {
    return null;
  }
}

/** 查询指定月份内本地有 PDF 文件的日期列表（升序）。 */
export function getPDFDatesForMonth(
  pdfRoot: string,
  year: number,
  month: number,
): string[] {
  const yearDir = join(pdfRoot, String(year));
  if (!existsSync(yearDir)) return [];

  try {
    const files = readdirSync(yearDir);
    const dates: string[] = [];
    const prefix = String(year);

    for (const file of files) {
      if (!file.endsWith(".pdf") || file.includes("-ITCN")) continue;
      // 匹配文件名开头的 YYYYMMDD
      const match = file.match(/^(\d{4})(\d{2})(\d{2})/);
      if (match && match[1] && match[2] && match[3]) {
        const fileMonth = parseInt(match[2], 10);
        if (fileMonth === month) {
          dates.push(`${match[1]}-${match[2]}-${match[3]}`);
        }
      }
    }

    return dates.sort((a, b) => a.localeCompare(b));
  } catch {
    return [];
  }
}
