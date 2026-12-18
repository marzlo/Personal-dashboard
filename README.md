# Leyo 個人待辦 Dashboard

網址（部署後）：https://marzlo.github.io/Personal-dashboard/

一頁看完「我自己的待辦」：手動新增的事項，加上自動從其他 dashboard / Jira 彙總進來的項目。

## 資料從哪裡來

| 來源 | 怎麼拿 | 什麼會變成待辦 |
|---|---|---|
| 手動 | 頁面上新增，存在本 repo 的 `todos.json` | 全部 |
| Jira | `MY_JQL`（指派給我、未完成、排除 R1L 專案） | 指派給我、還沒完成的票；標題有 SWE2/SWE3/SWE5 的不列（`MY_EXCLUDE_SUMMARY`） |
| RAR | `marzlo.github.io/RAR/data.json` | 跟 RAR dashboard 一樣的 **PM 待辦** 四種情況，且 Jira assignee 是我（`MY_ASSIGNEE`）（同步回覆 / 建 RTC 票 / Draft 改 Submit / Wait RAR 切狀態），期限 = 當天 |
| SYS2 | `marzlo.github.io/SYS2/data.json` | assignee 是我、還沒完成的 BL sub-task，最近 `SYS2_DAYS` 天（預設 3）內新建或有新附件 |
| CPAA | `CPAA_Dash` repo 的 `harman_deps.json`、`flextech_deps.json`、`pretest_deadlines.json` | 沒隱藏的 Harman 相依項目（等 Harman）、Flextech 相依項目（等 Flextech）、每個 Pretest 期限一筆（還沒修好的 bug 數） |

規則都在 `scripts/build_dashboard.py` 最上面，要調整改那裡。

## 運作方式

```
.github/workflows/refresh-dashboard.yml  # 平日台北 08:27–19:27 每小時（排在 RAR 之後），也可在頁面按「更新資料」
scripts/fetch_sources.py                 # 抓 RAR / SYS2 / CPAA / Jira，以及所有相關 Jira key 的最新狀態 -> raw_sources.json
scripts/build_dashboard.py               # 套規則變成 inbox 項目，嵌進 template.html -> site/index.html
scripts/template.html                    # 頁面（要改外觀改這支）
todos.json                               # 手動待辦 + 對自動項目的覆寫 + 自訂連結（頁面直接寫回這個檔）
lessons/                                 # 經驗，一則一個 markdown
```

### 自動項目和手動編輯不會互相覆蓋

每個自動項目有固定 id（例如 `rar:NR1LD-1242:copy`、`harman:NR1LT-7747`、`pretest:2026-12-21`）。
在頁面上對它打勾、延後、改期限、加備註，只會寫進 `todos.json` 的 `over` 欄位，下次重抓不會被洗掉。

- 來源那邊結案（Jira 變 Done、Pretest bug 全修完）→ 自動移到「已完成」。
- RAR 票換到下一個 PM 步驟時 id 會變，所以就算之前打過勾也會再出現。
- 某個來源這次抓失敗 → 頁面上方顯示警告，該來源的項目只是暫時不出現，不會被當成完成。
- 已經從所有來源消失超過 30 天的覆寫會自動清掉。

## 頁面用法

- 新增：`明天 !h #CPAA @Santosh 追 BSP R8 的 ICS reset NR1LT-7747`
  - 期限：`今天` `明天` `後天` `週五` `下週一` `12/24` `2026-12-24` `+3d`
  - 優先度：`!h` `!m` `!l`；等誰：`@名字`（會出現在「等別人」）；標籤：`#xxx`
  - 標題裡的 Jira key 自動變連結，並顯示最新狀態（下次建置後）
- 頁籤：今天（逾期 + 今天到期 + 釘選）、本週、等別人、全部未完成、已延後、已完成
- 每列：✓ 完成、📌 釘選到今天、⏰ 延後、✎ 編輯、🗑 刪除（只限手動項目）
- 快速連結：上方固定有 CPAA / RAR / SYS2 / 個人待辦的 Dashboard、Repo、Actions 連結；按「＋ 連結」可以自己加
  （貼 GitHub repo 例如 `marzlo/xxx` 會自動帶出三個連結，其他網址就是一般連結），存在 `todos.json` 的 `links`
- 按 `/` 直接跳到新增輸入框

## 📘 經驗（lessons learned）

- 每則經驗是 `lessons/YYYY-MM-DD-slug.md`（格式見 `lessons/_template.md`），推上 main 就會重建。
- 待辦每一列的 📘：標記「之後要整理成經驗」，會出現在「📘 經驗 → 待整理」。
- 「💡 建議整理」：最近 30 天完成、且逾期才完成 / 等過別人 / 有備註 / 高優先的項目，以及卡很久的項目；🙈 表示不用整理。
- 經驗檔的 `keys`、`todos` 會讓相關待辦顯示「📘 經驗」連結。
- 每次建置都會把 `site/data.json` 存到 `snapshot` 分支，讓 Claude 在對話裡讀得到目前的待辦和經驗，用來建議要整理什麼。

## 第一次設定（只要做一次）

0. **第一次推上 GitHub**：雙擊 `push-update.bat`（資料夾還不是 git repo 時，它會自動 `git init` 並連到 marzlo/Personal-dashboard）。
1. **Secrets**：repo → Settings → Secrets and variables → Actions，新增 `JIRA_EMAIL`、`JIRA_API_TOKEN`
   （沿用 CPAA_Dash / RAR 那組；secrets 各 repo 獨立，要再建一次）。`currentUser()` 就是這組帳號。
2. **Pages**：Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。
3. **跑一次**：Actions → Refresh Personal Dashboard → Run workflow。
4. **Token**（要在頁面上編輯時）：開頁面按 🔑 Token，貼上 fine-grained token：
   Repository access 選 `marzlo/Personal-dashboard`（可以連 CPAA_Dash / RAR / SYS2 一起勾，一支共用），
   **Contents** 與 **Actions** 都設 Read and write。Token 只存在你的瀏覽器。

## 注意：資料公開性

GitHub Free 的 Pages 只能從 public repo 發布，頁面和 `todos.json` 都是公開可見的（包括手動待辦的內容與備註）。
Jira 連結需要登入才能開。

## 本機測試

```
LOCAL_RAR=rar.json LOCAL_SYS2=sys2.json LOCAL_CPAA_DIR=../CPAA_Dash python scripts/fetch_sources.py
python scripts/build_dashboard.py      # -> site/index.html，直接用瀏覽器打開
```
