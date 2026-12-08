import sqlite3

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# 设置中文字体
plt.rcParams["font.sans-serif"] = ["WenQuanYi Zen Hei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ========== 从数据库读取数据 ==========
conn = sqlite3.connect("../maozedong_quotes.db")

# 查询1：只含"毛主席语录"（没有书名号，真正独立刊发的语录）
query1 = """
SELECT date, title
FROM articles
WHERE title = '毛主席语录'
  AND date IS NOT NULL
  AND date != ''
"""
df_quotes = pd.read_sql_query(query1, conn)

# 查询2：包含"毛主席语录"的所有记录（含新闻标题等）
query2 = """
SELECT date, title
FROM articles
WHERE title LIKE '%毛主席语录%'
  AND date IS NOT NULL
  AND date != ''
"""
df_all = pd.read_sql_query(query2, conn)

# 查询3：标题中包含"毛主席语录"字样但不是"毛主席语录"（新闻标题等）
query3 = """
SELECT date, title
FROM articles
WHERE title LIKE '%毛主席语录%'
  AND title != '毛主席语录'
  AND date IS NOT NULL
  AND date != ''
"""
df_other = pd.read_sql_query(query3, conn)
conn.close()

# ========== 处理数据：独立语录 ==========
df_quotes["date"] = pd.to_datetime(df_quotes["date"])
df_quotes["year"] = df_quotes["date"].dt.year
df_quotes["month"] = df_quotes["date"].dt.month

monthly_counts_quotes = (
    df_quotes.groupby(["year", "month"]).size().reset_index(name="数量")
)

min_date_quotes = df_quotes["date"].min()
max_date_quotes = df_quotes["date"].max()
all_months_quotes = pd.date_range(start=min_date_quotes, end=max_date_quotes, freq="MS")

monthly_full_quotes = pd.DataFrame(
    {
        "year": all_months_quotes.year,
        "month": all_months_quotes.month,
        "date": all_months_quotes,
    }
)

monthly_full_quotes = monthly_full_quotes.merge(
    monthly_counts_quotes, on=["year", "month"], how="left"
)
monthly_full_quotes["数量"] = monthly_full_quotes["数量"].fillna(0).astype(int)

heatmap_quotes = monthly_full_quotes.pivot_table(
    index="year", columns="month", values="数量", fill_value=0
).astype(int)

month_names = [
    "1月",
    "2月",
    "3月",
    "4月",
    "5月",
    "6月",
    "7月",
    "8月",
    "9月",
    "10月",
    "11月",
    "12月",
]
heatmap_quotes.columns = month_names

# ========== 处理数据：所有包含"毛主席语录"的记录 ==========
df_all["date"] = pd.to_datetime(df_all["date"])
df_all["year"] = df_all["date"].dt.year
df_all["month"] = df_all["date"].dt.month

monthly_counts_all = df_all.groupby(["year", "month"]).size().reset_index(name="数量")

min_date_all = df_all["date"].min()
max_date_all = df_all["date"].max()
all_months_all = pd.date_range(start=min_date_all, end=max_date_all, freq="MS")

monthly_full_all = pd.DataFrame(
    {"year": all_months_all.year, "month": all_months_all.month, "date": all_months_all}
)

monthly_full_all = monthly_full_all.merge(
    monthly_counts_all, on=["year", "month"], how="left"
)
monthly_full_all["数量"] = monthly_full_all["数量"].fillna(0).astype(int)

heatmap_all = monthly_full_all.pivot_table(
    index="year", columns="month", values="数量", fill_value=0
).astype(int)

heatmap_all.columns = month_names

# ========== 处理数据：包含"毛主席语录"但不是"毛主席语录" ==========
df_other["date"] = pd.to_datetime(df_other["date"])
df_other["year"] = df_other["date"].dt.year
df_other["month"] = df_other["date"].dt.month

monthly_counts_other = (
    df_other.groupby(["year", "month"]).size().reset_index(name="数量")
)

if df_other.shape[0] > 0:
    min_date_other = df_other["date"].min()
    max_date_other = df_other["date"].max()
    all_months_other = pd.date_range(
        start=min_date_other, end=max_date_other, freq="MS"
    )
else:
    # 如果没有数据，用空范围
    min_date_other = pd.Timestamp.now()
    max_date_other = pd.Timestamp.now()
    all_months_other = pd.date_range(
        start=min_date_other, end=max_date_other, freq="MS"
    )

monthly_full_other = pd.DataFrame(
    {
        "year": all_months_other.year,
        "month": all_months_other.month,
        "date": all_months_other,
    }
)

monthly_full_other = monthly_full_other.merge(
    monthly_counts_other, on=["year", "month"], how="left"
)
monthly_full_other["数量"] = monthly_full_other["数量"].fillna(0).astype(int)

heatmap_other = monthly_full_other.pivot_table(
    index="year", columns="month", values="数量", fill_value=0
).astype(int)

heatmap_other.columns = month_names

# ========== 绘制三张热力图 ==========

# 图1：独立语录（title = '毛主席语录'）
fig1, ax1 = plt.subplots(figsize=(14, 8))
cmap = sns.color_palette("Reds", as_cmap=True)
vmax1 = heatmap_quotes.values.max()
if vmax1 == 0:
    vmax1 = 1

sns.heatmap(
    heatmap_quotes,
    annot=True,
    fmt="d",
    cmap=cmap,
    cbar_kws={"label": "当月刊发条数"},
    linewidths=0.5,
    linecolor="gray",
    ax=ax1,
    vmin=0,
    vmax=vmax1,
)
ax1.set_xlabel("月份", fontsize=12)
ax1.set_ylabel("年份", fontsize=12)
ax1.set_title("分月份的《人民日报》刊发《毛主席语录》热力图", fontsize=14)
plt.tight_layout()
plt.savefig("语录热力图_独立刊发.png", dpi=300, bbox_inches="tight")
plt.show()

# 图2：所有包含"毛主席语录"的记录（含新闻标题）
fig2, ax2 = plt.subplots(figsize=(14, 8))
cmap = sns.color_palette("Reds", as_cmap=True)
vmax2 = heatmap_all.values.max()
if vmax2 == 0:
    vmax2 = 1

sns.heatmap(
    heatmap_all,
    annot=True,
    fmt="d",
    cmap=cmap,
    cbar_kws={"label": "当月刊发条数"},
    linewidths=0.5,
    linecolor="gray",
    ax=ax2,
    vmin=0,
    vmax=vmax2,
)
ax2.set_xlabel("月份", fontsize=12)
ax2.set_ylabel("年份", fontsize=12)
ax2.set_title("分月份的《人民日报》刊发的包含“毛主席语录”的素材热力图", fontsize=14)
plt.tight_layout()
plt.savefig("语录热力图_包含所有.png", dpi=300, bbox_inches="tight")
plt.show()

# 图3：包含"毛主席语录"但不是"毛主席语录"（新闻标题等）
fig3, ax3 = plt.subplots(figsize=(14, 8))
cmap = sns.color_palette("Reds", as_cmap=True)
vmax3 = heatmap_other.values.max()
if vmax3 == 0:
    vmax3 = 1

sns.heatmap(
    heatmap_other,
    annot=True,
    fmt="d",
    cmap=cmap,
    cbar_kws={"label": "当月刊发条数"},
    linewidths=0.5,
    linecolor="gray",
    ax=ax3,
    vmin=0,
    vmax=vmax3,
)
ax3.set_xlabel("月份", fontsize=12)
ax3.set_ylabel("年份", fontsize=12)
ax3.set_title(
    "分月份的《人民日报》刊发的包含“毛主席语录”但不是《毛主席语录》的素材热力图",
    fontsize=14,
)
plt.tight_layout()
plt.savefig("语录热力图_其他包含.png", dpi=300, bbox_inches="tight")
plt.show()

# ========== 统计摘要 ==========
print("=" * 60)
print("统计摘要")
print("=" * 60)
print(f"\n【独立刊发「毛主席语录」】")
print(f"  总条数: {df_quotes.shape[0]} 条")
print(
    f"  日期范围: {min_date_quotes.strftime('%Y-%m-%d')} 至 {max_date_quotes.strftime('%Y-%m-%d')}"
)
print(f"  涉及年份: {heatmap_quotes.index.min()} - {heatmap_quotes.index.max()}")

print(f"\n【所有包含「毛主席语录」的记录】")
print(f"  总条数: {df_all.shape[0]} 条")
print(
    f"  日期范围: {min_date_all.strftime('%Y-%m-%d')} 至 {max_date_all.strftime('%Y-%m-%d')}"
)
print(f"  涉及年份: {heatmap_all.index.min()} - {heatmap_all.index.max()}")

print(f"\n【包含「毛主席语录」但不是「毛主席语录」的记录（新闻标题等）】")
print(f"  总条数: {df_other.shape[0]} 条")
if df_other.shape[0] > 0:
    print(
        f"  日期范围: {min_date_other.strftime('%Y-%m-%d')} 至 {max_date_other.strftime('%Y-%m-%d')}"
    )
    print(f"  涉及年份: {heatmap_other.index.min()} - {heatmap_other.index.max()}")
else:
    print("  无数据")
print("=" * 60)
