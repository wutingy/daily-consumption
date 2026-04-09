# AI Context — Daily Consumption Analyzer

本文件供 Claude 在校正對帳單資料時參考，記錄所有業務規則與技術細節。

---

## 專案結構

- `assets/eStatement_YYYYMM.pdf` — 原始 PDF（密碼：F227597537）
- `data/transactions.json` — 解析後快取，校正目標
- `src/parse_pdf.py` — PDF 解析、OCR 修正、分類規則
- `src/render.py` — HTML 報告產生
- `run.py` — CLI 入口（`--skip-ocr` 跳過解析直接產報告）
- `pdf2img.py` — PDF 轉 PNG（DPI=300，存至 `/tmp/stmt_pages/`）

## transactions.json 結構

每筆交易欄位：
```json
{
  "tx_date": "2026/03/13",
  "posting_date": "2026/03/18",
  "amount": 663,
  "foreign_currency": "SGP",
  "foreign_amount": 663.0,
  "merchant": "水費",
  "category": "水電",
  "alert": false,
  "card": "副卡1"
}
```
- `amount` 負數 = 繳款、退款、折抵
- `card` 省略 = 正卡；值為「副卡1」或「副卡2」

---

## 副卡分界規則

PDF 交易明細中，卡號分隔列決定後續交易歸屬：
- `卡號：450307******4504` 以下 → **副卡1**
- `卡號：450307******9746` 以下 → **副卡2**
- 分隔列之前 → **正卡**

YouTube Premium 固定在副卡1（卡號 4504）。

---

## 分類規則（優先順序，先符合者優先）

| 分類 | 關鍵字範例 |
|------|-----------|
| 手續費 | 國外交易手續費、450307 |
| 電信 | 中華電信、APE中華電信 |
| 訂閱服務 | YouTube、酷澎WOW |
| 水電 | 台電電費、省水、水費 |
| 稅費 | 綜所稅、房屋稅、地價稅 |
| 保險 | 富邦產物 |
| 醫療 | 馬偕、可一醫療、杏一醫療 |
| 超市/食材 | 里仁、主婦聯盟、桂田喜來登、彰農玟醋 |
| 運動用品 | DECATHLON、迪卡儂 |
| 外食 | 麥當勞、印度香料王 |
| 旅遊 | kkday、固得租賃、城市車旅、高雄美術館 |
| 交通 | 中油、臺鐵、嘉鐵、冠成汽車行 |
| 網購 | 蝦皮、COUPANG、momo、SHOPEE、PayNow、良興 |
| 退款 | 商家名稱含「退款」字樣 |
| 繳款/折抵 | amount < 0 且非退款（回饋金折抵、自動扣繳） |

---

## 警示邏輯

| 項目 | 條件 | 說明 |
|------|------|------|
| 異常訂閱 | `alert: true` | 非 YouTube Premium 的訂閱服務 |
| 繳款筆數異常 | `category == 繳款/折抵` 筆數 ≠ 2 | 每期應恰好 2 筆：回饋金折抵 + 自動扣繳 |
| 自動扣款異常 | 扣款金額 > `previous_balance` | 正常扣款會 ≤ 上月應繳（差額為回饋折抵） |
| 回饋金折抵異常 | 本期折抵 ≠ 上月 `cashback_balance` | 每期回饋金應與上月本期回饋金吻合 |
| 水費偏高 | 當月水費 > 各月均值 × 1.3 | 水費監測區塊顯示 |

---

## 命名慣例

| 商家 | 標準名稱 |
|------|---------|
| 自動扣款 | `自動扣繳 YYYY/MM月` |
| 回饋折抵 | `回饋金自動折抵` |
| 省水水費 | `水費` |
| 有退款 | `{原商家} 退款`（例：臺鐵 退款） |
| COUPANGCO 等變體 | `COUPANG 酷澎` |

---

## 校正工作流程

1. 使用者提供：
   - **第 1 頁截圖**：讀取並填入 `summary.current_balance`（本期應繳總額）、`summary.cashback_balance`（本期回饋金）、`summary.due_date`（繳款截止日）
   - **第 2 頁截圖**：逐筆讀取日期、金額、商家名稱、副卡分界，直接建立交易資料
2. 用 Python script 寫入或更新 `data/transactions.json`
3. 執行 `python3 run.py` 重新產生報告

> HSBC 使用自訂字型導致文字全部錯位，純截圖判讀比 OCR 更準確。

---

## 常見商家識別

- `省水AA060820048` = 水費
- `COUPANGCO..LTD` = COUPANG 酷澎
- `APE中華電信` = 中華電信（APE 是系統前綴）
- `台東桂田喜來登酒店` = 超市/食材（買麵包，非住宿）
- `GooGleYouTuBePremiu` = YouTube Premium
