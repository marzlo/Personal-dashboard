---
title: 認證 Bench 數量 = Bench 設定數 × 收件地點；設定要在下 PO 前問清楚
date: 2026-12-19
tags: [CPAA, Bench, Flextech, J3U/J1U]
keys: []
todos: [m:mxt89kcidlgo]
---
## 背景

J3U / J1U 要跟 Flextech 談 CPAA 認證 bench 的合約，得先估要做幾台。這次拿 R1L-R（1st launch DT/HDCC、2nd launch VF / Toro / Fastback）的 bench 配置當 benchmark，資料來自 12/17 的 CPAA Certification Weekly sync。

![認證 Bench 數量怎麼算](img/bench-count-formula.png)

## 發生什麼事、為什麼

**R1L-R 一共做了 23 台**：DT/HDCC 8 台，VF、Toro、Fastback 各 5 台。下面是 R1L-R 每一台 bench 的配置和去向：

![R1L-R 認證 bench 配置與收件地點](img/bench-allocation-r1lr.png)

從這張表可以看出數量是怎麼來的：

- **每一種 bench 設定，基本上要送 5 個地方**：
  - TS：CP、AA 各 1 台，開發和 pretest 用，瀋陽
  - Pegatron：AA，台北
  - Google：AA 3PL，美國
  - UL：CP audit，蘇州
- **DT/HDCC 有 3 種設定，所以是 8 台**：
  - 3.5" cluster＋內建 amp：4 台，主設定
  - 7" cluster＋內建 amp：2 台，只送 AA 的 Google 和 Pegatron
  - 7" cluster＋外接 amp：2 台，只送 CP 的 TS 和 UL。這個設定是 Apple 指定一定要的
- **VF、Toro、Fastback 各只有 1 種設定**，所以各 5 台。
- **會讓設定分開的因素**：
  - 螢幕尺寸或方向
  - USB hub（晶片）
  - mic 數量
  - cluster 尺寸
  - 內建或外接 amp

  VF 的螢幕跟 Fastback 一樣大，但 USB 不同，所以還是要另外做一組。

**R1L-R 踩過的坑：**
- **範疇太晚定**：Promaster 後來才加進 1st launch，只好在「跟 STLA 協調把 8 台拆成 4＋4」和「臨時請 Flextech 趕做 4 台」之間選一個。
- **收到的 bench 跟設定不符**：第一台 bench 只有 1 個 mic，但 HDCC/DT 的設定是 2 mic。
- **沒有保留 adb port**：要抓 log 只能拆主機。
- **驗收時問題很多**：按鍵沒反應、外接 amp 沒聲音、螢幕開不了機。最後 8 台雖然都修到可以用，但花了不少時間。

## 我怎麼處理

把 R1L-R 的算法套到 J3U / J1U：

- **J3U 和 J1U 分開認證**，所以兩台車各要一組 bench。
- **SBOX 沿用 226/376**，所以 USB hub 和 mic（1 mic）應該跟 226/376 一樣，不會讓設定變多。
- **螢幕是新的**：J3U 14.46"、J1U 12.3"，都是 disassociated（FPD-Link III），所以兩台車的 bench 一定要各自做。
- **cluster 尺寸和內建或外接 amp，UCR 都沒寫**：已請 Hedy 跟客戶確認（12/19 寄信）。
- **目前先以 J3U、J1U 各 10 台估算**，等 cluster 和 amp 確認後再調整。
- **時程上 bench 會分兩批做**：J3U 從 2027/7 開始組 bench，J1U 從 2027/11 開始。所以合約可以談成「一份合約、兩批交貨」。

![J3U / J1U 認證時程（2027–2028）](img/j3u-j1u-cert-timeline.png)

## 下次怎麼做

1. **先列出每台車的 bench 設定清單**：逐項確認螢幕尺寸或方向、USB hub、mic 數、cluster 尺寸、內建或外接 amp。只要有一項不同，就算不同設定。
2. **問清楚每種設定要送哪裡**：主設定通常 5 處（TS CP、TS AA、Pegatron、Google、UL）。次要設定只送要測那個差異的地方，通常 2 台。也要問 Apple 或 Google 有沒有指定一定要測的設定，例如外接 amp。
3. **數量 = 每種設定的收件數加總**。分開認證的車型，每台車各算一次。
4. **對照時程往回推**：bench 設定要在 STLA 開始出零件（Ship Parts）、Flextech 開始組 bench 之前定案。車型分批認證的話，bench 也分批交貨。
5. **合約或 PO 要寫明**：
   - 每種設定的 mic 數、cluster 和 amp 規格
   - **一定要保留 adb／debug port**
   - 驗收標準
   - 壞掉時的維修時效或備品
6. **範疇一變就重算**：有新車型加進來，或認證要分批時，馬上重新評估 bench 數量和交期，不要等到要測了才追加。
