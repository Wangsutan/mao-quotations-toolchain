/** 语录文章记录 */
export interface Article {
  date: string;
  edition: string;
  title: string;
  content: string;
  url: string;
}

/** 日历上某一天的状态 */
export interface CalendarDay {
  day: number;
  date: string;
  hasQuote: boolean;
  hasPDF: boolean;
  isToday: boolean;
}
