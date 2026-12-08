我有一份json文件，用来保存已经收录的名言数据。包括经典版《毛主席语录》的417条语录，以及后来从人民日报新增的一些毛主席语录语录。我还有一个sqlite3数据库，里面保存的是单纯的从人民日报新增的一些语录。json文件里的从人民日报新增的一些毛主席语录语录，就是从这个sqlite3数据库导出再导入的。

现在我要求，将json文件里的名言，通过`collections`字段，来分别存储到相应sqlite3数据库里。该字段应该有`"毛主席语录"`、`"人民日报刊载"`和`"Capital I"`。`"人民日报刊载"`这个字段，不需要存储，因为它本身就是从数据库导出的。数据库结构如下：

```sql
❯ sqlite3 maozedong_quotes.db
SQLite version 3.53.1 2026-05-05 10:34:17
Enter ".help" for usage hints.
sqlite> .tables
articles
sqlite> .schema articles
CREATE TABLE articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            edition TEXT,
            title TEXT,
            content TEXT,
            url TEXT UNIQUE,
            matched_keyword TEXT
        );
sqlite>
```

导出其他字段、保存到数据库的时候，参考这个数据库结构。

另外，我还要求，能够从已经形成的新数据库，反向形成这样的json。但是注意，这个时候，`"collections": ["人民日报刊载"]`要改成`"collections": ["人民日报刊载的《毛主席语录》"]`

这个json文件里还有翻译、词汇和笔记。这三种对应数据，是根据id同原文关联起来的。这些数据也保存在数据库里，但是应该怎么保存比较好？

先别着急出代码，分析一下这个需求。

---

数据库里的毛主席语录和人民日报刊载的《毛主席语录》，存在重合和差异。因为人民日报是后来刊载的，从经典版《毛主席》拿过来不少语录来刊载。

要求：

1. 从这两个相应的表里，拿出语录内容进行比较。
2. 要区分出各种情况：毛主席语录里有，人民日报刊载的《毛主席语录》没有的；前者有，后者有的；前者没有，后者有的。
3. 比较时，把标点符号去掉，以免干扰。
4. 有些语录只是有些许差别，或者多一句少一句这样的。怎么找出来？能不能用向量运算实现？
