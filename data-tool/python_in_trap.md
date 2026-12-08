# Python `in` 操作符的陷阱：列表 vs 字符串

## 问题

`db_io/_importer.py` 中的 collection 过滤逻辑：

```python
skip_collections = ["人民日报刊载"]  # DEFAULT_SKIP_COLLECTIONS
collections = quote.get("collections", [])  # e.g. ["人民日报刊载的《毛主席语录》"]

if any(skip in collections for skip in skip_collections):
    # 跳过这条语录
```

**关键：这里的 `in` 对列表做的是精确元素匹配，不是子串匹配。**

| 表达式 | 结果 | 说明 |
|--------|------|------|
| `"人民日报刊载" in ["人民日报刊载的《毛主席语录》"]` | `False` | 列表的 `in`：元素必须完全相等 |
| `"人民日报刊载" in "人民日报刊载的《毛主席语录》"` | `True` | 字符串的 `in`：子串匹配 |
| `"人民日报刊载的《毛主席语录》" in ["人民日报刊载的《毛主席语录》"]` | `True` | 列表的 `in`：完全相等则匹配 |

## 历史

这个参数本身不是 bug——它设计为精确匹配。问题是 `DEFAULT_SKIP_COLLECTIONS` 的默认值 `"人民日报刊载"` 是在 collection 命名规范改为 `"人民日报刊载的《毛主席语录》"` **之前**设定的。改名后默认值没有跟着更新，导致默认值不再匹配任何实际数据。

但 `--skip-collection` 功能本身是正确的：如果你传 `--skip-collection "人民日报刊载的《毛主席语录》"`，它就能正常工作。

多位 AI 助手看到这段代码时，都误以为 `in` 在做子串匹配，认为 `DEFAULT_SKIP_COLLECTIONS` 已经失效。实际上它只是默认值过期了——传一个完整匹配的 collection 名即可正常工作。

## 教训

```python
# 列表的 in：精确元素匹配
any(skip in collection_list for skip in skip_list)
# 等价于：any(skip == item for item in collection_list for skip in skip_list)

# 字符串的 in：子串匹配
any(skip in item for item in collection_list for skip in skip_list)
```

当 `collections` 是列表时，看清楚你要的是**精确匹配**还是**子串匹配**，用对遍历层次。

## 相关文件

- `语录数据工具（独立项目）/db_io/_importer.py `（过滤逻辑）
- `语录数据工具（独立项目）/db_io/_cli.py`（参数定义）
- `语录数据工具（独立项目）/db_io/_config.py`（默认值）

## 现状

`DEFAULT_SKIP_COLLECTIONS = ["人民日报刊载"]` 是旧命名的遗留产物。改成 `["人民日报刊载的《毛主席语录》"]` 就能让默认跳过正常工作。但因目前不需要默认跳过任何 collection，保留原值不影响功能。
