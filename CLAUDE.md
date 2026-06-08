# Claude Code Instructions

## 執行指令

本機 PATH 上**沒有** `python`，一律使用 `python3`（或 `/usr/bin/python3`）。

## 帳單 PDF 轉資料流程

**不可直接將辨識結果寫入 JSON。** 必須：逐筆列出 → 使用者確認 → 才寫入 `data/transactions.json`。
原因：LLM 對密集數字/表格容易產生幻覺，直接寫入會造成難以察覺的錯誤資料。

### 建議做法：混合抽取（降低數字幻覺）

HSBC eStatement PDF 有兩個特性：(1) **有密碼保護**；(2) **中文商家名稱是 CID 字型，無法用文字抽取**（這正是要走圖片辨識的原因）。但日期與金額可以可靠地從文字層取得，因此採混合法：

1. **日期 + 金額 → 從 PDF 文字層抽取**（精確，非 OCR 猜測）
   - `pdftotext -layout -upw <密碼> <pdf> -`，或 `pdfplumber`（`open(..., password=...)`）
   - 密碼存在本機 `.claude/settings*.json` 的 allow 規則裡，請沿用；**勿將密碼值寫進任何 checked-in 檔案**。
2. **商家名稱 → 從渲染圖片讀取**
   - `python3 src/pdf_to_images.py <pdf> --password <密碼> --pages <N>`
   - 表格很密時，用 PIL 裁切 / 放大局部再讀，辨識更準。
3. **逐筆列給使用者確認**（交易日、入帳日、商家、金額、分類），等明確「確認」後才寫入。
4. **自我驗證後才寫入**：
   - Checksum：`期初餘額(previous_balance) + 所有交易金額 = 期末餘額(current_balance)`
   - 繳款筆數：每期「繳款/折抵」應恰好 2 筆
   - 金額正負：消費為正；繳款 / 折抵 / 退款為負
5. 寫入後 `PostToolUse` hook 會自動跑 `run.py` 重新產生報表。

### 卡別（`card` 欄位）

帳單以「卡號」分隔各卡區塊（卡號是該區塊的**標頭**，列在區塊交易之前）。
- 正卡 → `card: null`（報表顯示「正卡」）
- 副卡 → `"副卡1"` / `"副卡2"`

卡號末四碼對照維護在 `README.md` 與 `src/render.py` 的 `CARD_NUMBERS`；副卡若換卡導致末四碼變動，兩處一起更新。
