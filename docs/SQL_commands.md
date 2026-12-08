现在,我要你提供一些sql查询语句，满足以下需求：

1. 统计特定时间段内的总条数
2. 按月统计特定时间段内的条数
2. 按季度统计特定时间段内的条数
4. 统计每段有毛主席语录发表的连载时间，意思是，每次前一天每发表但是当天发表了，就算起点，然后往后看是否还有发表，如果有发表，就累积一次连载时间，但是如果当天之后每发表，连载就中断了。把连载开始和连载结束的日期区间记录下来，就算只连载一天（总计只有一天，前后都没发表），也记录下来。
5. 找到特定时间区间内最早的和最晚的一条。

---

针对你的需求，这里提供一组可直接在 SQLite 命令行或 DB Browser 中执行的 SQL 查询语句。以下语句均基于 `articles` 表，其中日期字段为 `date`（文本类型，格式 `YYYY-MM-DD`）。

---

```sql
SELECT COUNT(*) as total FROM articles;

SELECT * FROM articles LIMIT 10;
```

### 1. 统计特定时间段内的总条数

```sql
-- 统计 1965-01-01 至 1976-12-31 的总条数
SELECT COUNT(*) AS total_count
FROM articles
WHERE date BETWEEN '1965-01-01' AND '1976-12-31';
```

---

### 2. 按月统计特定时间段内的条数

```sql
-- 按月统计 1965-01-01 至 1976-12-31 的条数
SELECT 
    strftime('%Y-%m', date) AS month,
    COUNT(*) AS count
FROM articles
WHERE date BETWEEN '1965-01-01' AND '1976-12-31'
GROUP BY month
ORDER BY month;
```

---

### 3. 按季度统计特定时间段内的条数

```sql
-- 按季度统计 1965-01-01 至 1976-12-31 的条数
SELECT 
    strftime('%Y', date) || '-Q' || ((CAST(strftime('%m', date) AS INTEGER) - 1) / 3 + 1) AS quarter,
    COUNT(*) AS count
FROM articles
WHERE date BETWEEN '1965-01-01' AND '1976-12-31'
GROUP BY quarter
ORDER BY quarter;
```

---

### 4. 统计每段有语录发表的连续日期区间（连载区间）

这是你需求中最复杂的一个，核心思路是：**按日期排序，将连续发表的日期分组**（即前后两天都发表则属于同一“连载段”）。

```sql
WITH daily_publication AS (
    -- 1. 获取所有有语录发表的日期（去重）
    SELECT DISTINCT date
    FROM articles
    WHERE date BETWEEN '1965-01-01' AND '1976-12-31'
),
dated_with_grp AS (
    -- 2. 计算每个日期的“分组标识”：用日期减去行号，连续的日期会得到相同差值
    SELECT 
        date,
        julianday(date) - ROW_NUMBER() OVER (ORDER BY date) AS grp
    FROM daily_publication
)
-- 3. 按分组标识聚合，得到每个连续区间的起止日期和天数
SELECT 
    MIN(date) AS start_date,
    MAX(date) AS end_date,
    COUNT(*) AS days
FROM dated_with_grp
GROUP BY grp
ORDER BY start_date;
```

**说明**：
- `julianday(date)` 将日期转为儒略日数字，便于计算差值。
- 用 `ROW_NUMBER()` 给每个日期按顺序编号。
- 连续日期的 `(儒略日 - 行号)` 结果相同，从而被分到同一组。
- 结果会列出每一段连续有语录的“连载开始日”、“连载结束日”和持续天数。如果某天前后都没发表，它也会单独成为一段。

---

### 5. 找到特定时间区间内最早和最晚的一条

```sql
-- 在 1965-01-01 至 1976-12-31 区间内最早的一条
SELECT *
FROM articles
WHERE date BETWEEN '1965-01-01' AND '1976-12-31'
ORDER BY date ASC, id ASC
LIMIT 1;

-- 在 1965-01-01 至 1976-12-31 区间内最晚的一条
SELECT *
FROM articles
WHERE date BETWEEN '1965-01-01' AND '1976-12-31'
ORDER BY date DESC, id DESC
LIMIT 1;
```

---

### 附加：快速查看时间区间内所有有语录的日期（去重）

```sql
SELECT DISTINCT date
FROM articles
WHERE date BETWEEN '1965-01-01' AND '1976-12-31'
ORDER BY date;
```

---

### 使用建议

1. 将上述 SQL 语句中的时间范围（`'1965-01-01'` 和 `'1976-12-31'`）替换为你实际想查询的起止日期。
2. 在 SQLite 命令行或 DB Browser 的“执行 SQL”标签页中运行。
3. 查询结果可按需导出为 CSV 或 JSON 格式。

---

直接告诉我一条sql语句，查询每个出现了的日期 上面，有几条语录结果。

这条SQL语句可以查询每个日期有多少条语录记录：

```sql
SELECT 
    date,
    COUNT(*) as quote_count,
    GROUP_CONCAT(edition || ':' || title) as editions_and_titles
FROM articles 
GROUP BY date 
ORDER BY date;
```

如果你想只看有重复的（超过1条的）：

```sql
SELECT 
    date,
    COUNT(*) as quote_count,
    GROUP_CONCAT(edition || ':' || title) as editions_and_titles
FROM articles 
GROUP BY date 
HAVING COUNT(*) > 1
ORDER BY quote_count DESC, date;
```

如果你想查看补遗数据中哪些日期没有成功导入（对比CSV中的日期）：

```sql
-- 查看补遗数据中实际导入的日期和数量
SELECT 
    date,
    COUNT(*) as quote_count
FROM articles 
WHERE url LIKE '%reader.jojokanbao.cn%'
GROUP BY date 
ORDER BY date;
```

执行第一条SQL，看看输出结果。

---

SELECT date, COUNT(*) as cnt 
FROM articles 
WHERE url LIKE '%reader.jojokanbao.cn%' 
GROUP BY date 
ORDER BY date;


```sql
SELECT COUNT(*) as total_dates_with_one_quote
FROM (
    SELECT date
    FROM articles 
    GROUP BY date 
    HAVING COUNT(*) = 1
);
```

```sql
sqlite> SELECT date, edition, id, url
FROM articles
WHERE (date, edition) IN (
    SELECT date, edition
    FROM articles
    WHERE title = '毛主席语录'
    AND url LIKE '%cn.govopendata.com%'
    GROUP BY date, edition
    HAVING COUNT(*) > 1
)
AND title = '毛主席语录'
AND url LIKE '%cn.govopendata.com%'
ORDER BY date, edition, id;
```

**网页端有重复数据。**

```text
sqlite> SELECT date, edition, id, url
FROM articles
WHERE (date, edition) IN (
    SELECT date, edition
    FROM articles
    WHERE title = '毛主席语录'
    AND url LIKE '%cn.govopendata.com%'
    GROUP BY date, edition
    HAVING COUNT(*) > 1
)
AND title = '毛主席语录'
AND url LIKE '%cn.govopendata.com%'
ORDER BY date, edition, id;
╭────────────┬─────────┬──────┬────────────────────────────────────────────────────────────╮
│    date    │ edition │  id  │                            url                             │
╞════════════╪═════════╪══════╪════════════════════════════════════════════════════════════╡
│ 1970-01-02 │ 第1版   │ 1190 │ https://cn.govopendata.com/renminribao/1970/1/2/1/#392680  │
│ 1970-01-02 │ 第1版   │ 1191 │ https://cn.govopendata.com/renminribao/1970/1/2/1/#403533  │
│ 1970-01-03 │ 第1版   │ 1192 │ https://cn.govopendata.com/renminribao/1970/1/3/1/#392706  │
│ 1970-01-03 │ 第1版   │ 1193 │ https://cn.govopendata.com/renminribao/1970/1/3/1/#403559  │
│ 1970-01-04 │ 第1版   │ 1194 │ https://cn.govopendata.com/renminribao/1970/1/4/1/#392729  │
│ 1970-01-04 │ 第1版   │ 1195 │ https://cn.govopendata.com/renminribao/1970/1/4/1/#403582  │
│ 1970-01-05 │ 第1版   │ 1196 │ https://cn.govopendata.com/renminribao/1970/1/5/1/#392754  │
│ 1970-01-05 │ 第1版   │ 1197 │ https://cn.govopendata.com/renminribao/1970/1/5/1/#403607  │
│ 1970-01-06 │ 第1版   │ 1198 │ https://cn.govopendata.com/renminribao/1970/1/6/1/#392781  │
│ 1970-01-06 │ 第1版   │ 1199 │ https://cn.govopendata.com/renminribao/1970/1/6/1/#403634  │
│ 1970-01-07 │ 第1版   │ 1200 │ https://cn.govopendata.com/renminribao/1970/1/7/1/#392807  │
│ 1970-01-07 │ 第1版   │ 1201 │ https://cn.govopendata.com/renminribao/1970/1/7/1/#403660  │
│ 1970-01-08 │ 第1版   │ 1202 │ https://cn.govopendata.com/renminribao/1970/1/8/1/#392839  │
│ 1970-01-08 │ 第1版   │ 1203 │ https://cn.govopendata.com/renminribao/1970/1/8/1/#403692  │
│ 1970-01-09 │ 第1版   │ 1204 │ https://cn.govopendata.com/renminribao/1970/1/9/1/#392868  │
│ 1970-01-09 │ 第1版   │ 1205 │ https://cn.govopendata.com/renminribao/1970/1/9/1/#403721  │
│ 1970-01-10 │ 第1版   │ 1206 │ https://cn.govopendata.com/renminribao/1970/1/10/1/#392899 │
│ 1970-01-10 │ 第1版   │ 1207 │ https://cn.govopendata.com/renminribao/1970/1/10/1/#403752 │
│ 1970-01-11 │ 第1版   │ 1208 │ https://cn.govopendata.com/renminribao/1970/1/11/1/#392929 │
│ 1970-01-11 │ 第1版   │ 1209 │ https://cn.govopendata.com/renminribao/1970/1/11/1/#403782 │
│ 1970-01-12 │ 第1版   │ 1210 │ https://cn.govopendata.com/renminribao/1970/1/12/1/#392958 │
│ 1970-01-12 │ 第1版   │ 1211 │ https://cn.govopendata.com/renminribao/1970/1/12/1/#403811 │
│ 1970-01-13 │ 第1版   │ 1212 │ https://cn.govopendata.com/renminribao/1970/1/13/1/#392987 │
│ 1970-01-13 │ 第1版   │ 1213 │ https://cn.govopendata.com/renminribao/1970/1/13/1/#403840 │
│ 1970-01-14 │ 第1版   │ 1214 │ https://cn.govopendata.com/renminribao/1970/1/14/1/#393015 │
│ 1970-01-14 │ 第1版   │ 1215 │ https://cn.govopendata.com/renminribao/1970/1/14/1/#403868 │
│ 1970-01-15 │ 第1版   │ 1216 │ https://cn.govopendata.com/renminribao/1970/1/15/1/#393051 │
│ 1970-01-15 │ 第1版   │ 1217 │ https://cn.govopendata.com/renminribao/1970/1/15/1/#403904 │
│ 1970-01-16 │ 第1版   │ 1218 │ https://cn.govopendata.com/renminribao/1970/1/16/1/#393080 │
│ 1970-01-16 │ 第1版   │ 1219 │ https://cn.govopendata.com/renminribao/1970/1/16/1/#403933 │
│ 1970-01-17 │ 第1版   │ 1220 │ https://cn.govopendata.com/renminribao/1970/1/17/1/#393106 │
│ 1970-01-17 │ 第1版   │ 1221 │ https://cn.govopendata.com/renminribao/1970/1/17/1/#403959 │
│ 1970-01-18 │ 第1版   │ 1222 │ https://cn.govopendata.com/renminribao/1970/1/18/1/#393132 │
│ 1970-01-18 │ 第1版   │ 1223 │ https://cn.govopendata.com/renminribao/1970/1/18/1/#403985 │
│ 1970-01-19 │ 第1版   │ 1224 │ https://cn.govopendata.com/renminribao/1970/1/19/1/#393154 │
│ 1970-01-19 │ 第1版   │ 1225 │ https://cn.govopendata.com/renminribao/1970/1/19/1/#404007 │
│ 1970-01-20 │ 第1版   │ 1226 │ https://cn.govopendata.com/renminribao/1970/1/20/1/#393181 │
│ 1970-01-20 │ 第1版   │ 1227 │ https://cn.govopendata.com/renminribao/1970/1/20/1/#404034 │
│ 1970-01-21 │ 第1版   │ 1228 │ https://cn.govopendata.com/renminribao/1970/1/21/1/#393209 │
│ 1970-01-21 │ 第1版   │ 1229 │ https://cn.govopendata.com/renminribao/1970/1/21/1/#404062 │
│ 1970-01-22 │ 第1版   │ 1230 │ https://cn.govopendata.com/renminribao/1970/1/22/1/#393241 │
│ 1970-01-22 │ 第1版   │ 1231 │ https://cn.govopendata.com/renminribao/1970/1/22/1/#404094 │
│ 1970-01-23 │ 第1版   │ 1232 │ https://cn.govopendata.com/renminribao/1970/1/23/1/#393270 │
│ 1970-01-23 │ 第1版   │ 1233 │ https://cn.govopendata.com/renminribao/1970/1/23/1/#404123 │
│ 1970-01-24 │ 第1版   │ 1234 │ https://cn.govopendata.com/renminribao/1970/1/24/1/#393303 │
│ 1970-01-24 │ 第1版   │ 1235 │ https://cn.govopendata.com/renminribao/1970/1/24/1/#404156 │
│ 1970-01-25 │ 第1版   │ 1236 │ https://cn.govopendata.com/renminribao/1970/1/25/1/#393336 │
│ 1970-01-25 │ 第1版   │ 1237 │ https://cn.govopendata.com/renminribao/1970/1/25/1/#404189 │
│ 1970-01-26 │ 第1版   │ 1238 │ https://cn.govopendata.com/renminribao/1970/1/26/1/#393371 │
│ 1970-01-26 │ 第1版   │ 1239 │ https://cn.govopendata.com/renminribao/1970/1/26/1/#404224 │
│ 1970-01-27 │ 第1版   │ 1240 │ https://cn.govopendata.com/renminribao/1970/1/27/1/#393409 │
│ 1970-01-27 │ 第1版   │ 1241 │ https://cn.govopendata.com/renminribao/1970/1/27/1/#404262 │
│ 1970-01-28 │ 第1版   │ 1242 │ https://cn.govopendata.com/renminribao/1970/1/28/1/#393442 │
│ 1970-01-28 │ 第1版   │ 1243 │ https://cn.govopendata.com/renminribao/1970/1/28/1/#404295 │
│ 1970-01-29 │ 第1版   │ 1244 │ https://cn.govopendata.com/renminribao/1970/1/29/1/#393479 │
│ 1970-01-29 │ 第1版   │ 1245 │ https://cn.govopendata.com/renminribao/1970/1/29/1/#404332 │
│ 1970-01-30 │ 第1版   │ 1246 │ https://cn.govopendata.com/renminribao/1970/1/30/1/#393508 │
│ 1970-01-30 │ 第1版   │ 1247 │ https://cn.govopendata.com/renminribao/1970/1/30/1/#404361 │
│ 1970-01-31 │ 第1版   │ 1248 │ https://cn.govopendata.com/renminribao/1970/1/31/1/#393537 │
│ 1970-01-31 │ 第1版   │ 1249 │ https://cn.govopendata.com/renminribao/1970/1/31/1/#404390 │
│ 1971-04-15 │ 第1版   │ 1646 │ https://cn.govopendata.com/renminribao/1971/4/15/1/#406578 │
│ 1971-04-15 │ 第1版   │ 1647 │ https://cn.govopendata.com/renminribao/1971/4/15/1/#406678 │
│ 1976-09-24 │ 第1版   │ 3611 │ https://cn.govopendata.com/renminribao/1976/9/24/1/#480726 │
│ 1976-09-24 │ 第1版   │ 3612 │ https://cn.govopendata.com/renminribao/1976/9/24/1/#480826 │
│ 1976-09-25 │ 第1版   │ 3613 │ https://cn.govopendata.com/renminribao/1976/9/25/1/#480756 │
│ 1976-09-25 │ 第1版   │ 3614 │ https://cn.govopendata.com/renminribao/1976/9/25/1/#480856 │
│ 1976-09-26 │ 第1版   │ 3615 │ https://cn.govopendata.com/renminribao/1976/9/26/1/#480791 │
│ 1976-09-26 │ 第1版   │ 3616 │ https://cn.govopendata.com/renminribao/1976/9/26/1/#480891 │
│ 1977-03-05 │ 第3版   │ 3746 │ https://cn.govopendata.com/renminribao/1977/3/5/3/#485990  │
│ 1977-03-05 │ 第3版   │ 3747 │ https://cn.govopendata.com/renminribao/1977/3/5/3/#486000  │
│ 1978-02-25 │ 第1版   │ 3920 │ https://cn.govopendata.com/renminribao/1978/2/25/1/#498954 │
│ 1978-02-25 │ 第1版   │ 3921 │ https://cn.govopendata.com/renminribao/1978/2/25/1/#498955 │
```

INSERT INTO articles (date, edition, title, content, url, matched_keyword)
VALUES (
    '1966-06-14',
    '第1版',
    '毛主席语录',
    '人们的社会存在，决定人们的思想。
    而代 表先进阶级的正确思想，一旦被群
    众掌 握，就 会 变 成改 造 社 会、改 造 世 界 的
    物质力量。《人的正确思想是从那里来的？》',
    '无',
    '毛主席语录'
);

SELECT * FROM articles WHERE date = '1966-06-14';

INSERT INTO articles (date, edition, title, content, url, matched_keyword)
VALUES (
    '1966-06-13',
    '第1版',
    '毛主席语录',
    '学习马克思主义，不但要从书本上学，主要地还要通过阶级斗争、工作实践和接近工农群众，才能真正学到。《在中国共产党全国宣传工作会议上的讲话》',
    '无_1966-06-13_第1版',
    '毛主席语录'
);

```
DELETE FROM articles WHERE id = 3961;
```

```
SELECT 
    content,
    COUNT(*) AS 出现次数,
    MIN(date) AS 最早出现日期,
    MAX(date) AS 最晚出现日期,
    GROUP_CONCAT(DISTINCT date ORDER BY date) AS 所有出现日期
FROM articles
WHERE title = '毛主席语录'
  AND content IS NOT NULL
  AND content != ''
GROUP BY content
ORDER BY 出现次数 DESC, 最早出现日期 DESC;
```
