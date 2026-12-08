const { createApp, ref, computed, onMounted, watch } = Vue;

/**
 * 展示层「字格」归一（与 mao-banner/frontend/src/cell-grid.ts 同一套规矩）。
 *
 * 语料里有半角字符（半角逗号、ASCII 数字、半角空格、中点/着重号），步进只有 0.22~0.6 em，
 * 夹在汉字里那一格就塌下去 —— 用户最初报的「有的逗号跟别的不一样」就是它。
 * 语料本身保持逐字节原样（源数据层不动，2026-09-24 决定），归一由各消费方的展示层负责。
 *
 * 日历是**横排**页面，所以用「标点 + 间隔号 + 空格」归一，**数字保持西文**（横排规范写法）；
 * 竖排条幅（mao-banner）那套要连数字一起转全角，因为竖排每格必须正好 1em。
 *
 * 空格三条判据（与 cell-grid.ts 一致）：
 *   连排≥2 → 收成一个全角格；孤立且两侧都不是 ASCII 数字 → 删掉；紧挨 ASCII 数字 → 保留一个。
 * 刻意不动：`.`（可能是小数点/缩写点）、`—`（0.89em 是让 —— 两笔相接的设计）、ASCII 字母。
 */
const HALFWIDTH_TO_FULLWIDTH = {
  ",": "\uFF0C", ":": "\uFF1A", ";": "\uFF1B", "!": "\uFF01", "?": "\uFF1F",
  "(": "\uFF08", ")": "\uFF09",
  "\u00B7": "\u30FB", // 中点 ·   → 间隔号 ・
  "\u2022": "\u30FB", // 着重号 • → 间隔号 ・
};
const IDEOGRAPHIC_SPACE = "\u3000";
const isAsciiDigit = (ch) => ch >= "0" && ch <= "9";

function normalizeDisplayText(input) {
  if (!input) {
    return "";
  }
  const chars = [...input];
  let out = "";
  for (let i = 0; i < chars.length; i += 1) {
    const ch = chars[i];
    if (ch === " ") {
      let run = 0;
      while (i + run < chars.length && chars[i + run] === " ") {
        run += 1;
      }
      if (run >= 2) {
        out += IDEOGRAPHIC_SPACE;
      } else {
        const before = i > 0 ? chars[i - 1] : "";
        const after = i + run < chars.length ? chars[i + run] : "";
        if (isAsciiDigit(before) || isAsciiDigit(after)) {
          out += " ";
        }
      }
      i += run - 1;
      continue;
    }
    out += HALFWIDTH_TO_FULLWIDTH[ch] ?? ch;
  }
  return out;
}

const app = createApp({
  setup() {
    const today = ref("1966-05-16");
    const year = ref(1966);
    const month = ref(5);
    const quoteDates = ref(new Set());
    const pdfDates = ref(new Set());
    const selectedDate = ref(today.value);
    const selectedQuotes = ref([]);
    const loading = ref(false);
    const pdfUrl = ref(null);
    const pdfDate = ref(null);
    const pdfLoading = ref(false);
    const pdfError = ref(null);
    const yearOptions = [];
    for (let y = 1963; y <= 1979; y++) {
      yearOptions.push(y);
    }

    // 获取当前月份的所有PDF日期（排序）
    const currentMonthPDFs = computed(() => {
      return Array.from(pdfDates.value).sort();
    });

    // 获取当前PDF日期在列表中的索引
    const currentPDFIndex = computed(() => {
      if (!pdfDate.value) return -1;
      return currentMonthPDFs.value.indexOf(pdfDate.value);
    });

    const hasPreviousPDF = computed(() => {
      return currentPDFIndex.value > 0;
    });

    const hasNextPDF = computed(() => {
      return currentPDFIndex.value < currentMonthPDFs.value.length - 1;
    });

    const loadMonthData = async () => {
      try {
        const [quoteRes, pdfRes] = await Promise.all([
          fetch("/api/month/" + year.value + "/" + month.value),
          fetch("/api/month-pdfs/" + year.value + "/" + month.value),
        ]);
        const quoteData = await quoteRes.json();
        const pdfData = await pdfRes.json();
        if (quoteData.success) {
          quoteDates.value = new Set(quoteData.data);
        }
        if (pdfData.success) {
          pdfDates.value = new Set(pdfData.data);
        }
      } catch (e) {
        console.error("加载月份数据失败:", e);
      }
    };

    const loadQuote = async (dateStr) => {
      loading.value = true;
      try {
        const response = await fetch("/api/quote/" + dateStr);
        const data = await response.json();
        if (data.success) {
          selectedQuotes.value = data.data;
        } else {
          selectedQuotes.value = [];
        }
      } catch (e) {
        console.error("加载语录失败:", e);
        selectedQuotes.value = [];
      } finally {
        loading.value = false;
      }
    };

    const showDate = (dateStr) => {
      selectedDate.value = dateStr;
      loadQuote(dateStr);
      if (pdfDates.value.has(dateStr)) {
        viewPDF(dateStr);
      } else {
        pdfUrl.value = null;
        pdfDate.value = null;
        pdfError.value = null;
      }
    };

    const viewPDF = async (dateStr) => {
      pdfLoading.value = true;
      pdfError.value = null;
      pdfDate.value = dateStr;
      try {
        const url = "/api/pdf/" + dateStr + "?t=" + Date.now();
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000);
        const headResponse = await fetch(url, {
          method: "HEAD",
          signal: controller.signal,
        });
        clearTimeout(timeoutId);
        if (!headResponse.ok) {
          throw new Error("HTTP " + headResponse.status);
        }
        pdfUrl.value = url;
      } catch (e) {
        console.error("加载PDF失败:", e);
        pdfError.value = "PDF加载失败: " + e.message;
        pdfUrl.value = null;
      } finally {
        pdfLoading.value = false;
      }
    };

    const closePDF = () => {
      pdfUrl.value = null;
      pdfDate.value = null;
      pdfError.value = null;
    };

    const downloadPDF = () => {
      if (pdfUrl.value) {
        const a = document.createElement("a");
        a.href = pdfUrl.value;
        a.download = pdfDate.value + ".pdf";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
      }
    };

    const hasPDFForDate = (dateStr) => {
      return pdfDates.value.has(dateStr);
    };

    // 切换到上一篇PDF
    const prevPDFDate = () => {
      if (hasPreviousPDF.value) {
        const newDate = currentMonthPDFs.value[currentPDFIndex.value - 1];
        showDate(newDate);
      }
    };

    // 切换到下一篇PDF
    const nextPDFDate = () => {
      if (hasNextPDF.value) {
        const newDate = currentMonthPDFs.value[currentPDFIndex.value + 1];
        showDate(newDate);
      }
    };

    const prevYear = () => {
      if (year.value > 1963) {
        year.value--;
        loadMonthData();
        closePDF();
      }
    };

    const nextYear = () => {
      if (year.value < 1979) {
        year.value++;
        loadMonthData();
        closePDF();
      }
    };

    const prevMonth = () => {
      if (month.value === 1) {
        if (year.value > 1963) {
          year.value--;
          month.value = 12;
        } else {
          return;
        }
      } else {
        month.value--;
      }
      loadMonthData();
      closePDF();
    };

    const nextMonth = () => {
      if (month.value === 12) {
        if (year.value < 1979) {
          year.value++;
          month.value = 1;
        } else {
          return;
        }
      } else {
        month.value++;
      }
      loadMonthData();
      closePDF();
    };

    const goToday = () => {
      year.value = 1966;
      month.value = 5;
      loadMonthData();
      const todayStr = "1966-05-16";
      selectedDate.value = todayStr;
      loadQuote(todayStr);
      if (pdfDates.value.has(todayStr)) {
        viewPDF(todayStr);
      }
    };

    const onYearChange = () => {
      loadMonthData();
      closePDF();
    };
    const onMonthChange = () => {
      loadMonthData();
      closePDF();
    };

    const getDayClass = (day) => {
      if (!day) return "empty";
      let cls = "";
      if (day.isToday) cls += "today ";
      if (day.hasQuote && day.hasPDF) cls += "has-quote has-pdf ";
      else if (day.hasQuote) cls += "has-quote ";
      else if (day.hasPDF) cls += "has-pdf ";
      else cls += "no-quote no-pdf ";
      return cls.trim();
    };

    const calData = computed(() => {
      const firstDay = new Date(year.value, month.value - 1, 1);
      const lastDay = new Date(year.value, month.value, 0);
      const daysInMonth = lastDay.getDate();
      let startWeekday = firstDay.getDay();
      startWeekday = startWeekday === 0 ? 6 : startWeekday - 1;
      const weeks = [];
      let week = [];
      for (let i = 0; i < startWeekday; i++) {
        week.push(null);
      }
      for (let day = 1; day <= daysInMonth; day++) {
        const dateStr =
          year.value +
          "-" +
          String(month.value).padStart(2, "0") +
          "-" +
          String(day).padStart(2, "0");
        const isToday = dateStr === today.value;
        const hasQuote = quoteDates.value.has(dateStr);
        const hasPDF = pdfDates.value.has(dateStr);
        week.push({
          day,
          date: dateStr,
          hasQuote,
          hasPDF,
          isToday,
        });
        if (week.length === 7) {
          weeks.push(week);
          week = [];
        }
      }
      if (week.length > 0) {
        while (week.length < 7) {
          week.push(null);
        }
        weeks.push(week);
      }
      return weeks;
    });

    onMounted(() => {
      year.value = 1966;
      month.value = 5;
      loadMonthData();
      loadQuote(today.value);
    });

    return {
      normalizeDisplayText,
      year,
      month,
      today,
      yearOptions,
      calData,
      selectedDate,
      selectedQuotes,
      loading,
      pdfUrl,
      pdfDate,
      pdfLoading,
      pdfError,
      currentMonthPDFs,
      currentPDFIndex,
      hasPreviousPDF,
      hasNextPDF,
      showDate,
      viewPDF,
      closePDF,
      downloadPDF,
      hasPDFForDate,
      prevPDFDate,
      nextPDFDate,
      prevYear,
      nextYear,
      prevMonth,
      nextMonth,
      goToday,
      onYearChange,
      onMonthChange,
      getDayClass,
    };
  },
});
app.mount("#app");
