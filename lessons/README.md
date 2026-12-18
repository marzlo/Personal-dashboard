# Lessons learned

每則經驗一個檔案：`YYYY-MM-DD-short-slug.md`，格式見 `_template.md`。
推上 main 後 workflow 會重建，在待辦頁的「📘 經驗」頁籤出現。

- `keys`：相關 Jira key，待辦頁上有這些 key 的項目會顯示「📘 經驗」連結
- `todos`：從哪個待辦整理出來的（待辦 id，例如 `jira:NR1LT-7747`、`m:xxxx`、`harman:NR1LT-7747`），整理後就不再出現在「待整理」
- 以 `_` 開頭的檔案和這份 README 不會被列入
