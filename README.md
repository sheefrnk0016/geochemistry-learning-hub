# 地球化學學習室 · Geochemistry Atlas

[開啟學習網站](https://sheefrnk0016.github.io/geochemistry-learning-hub/)

一個總站、18 個學科館。保留 210 個教材入口，依 SHA-256 去重為 198 份 PDF、5,829 頁。原始 PDF、逐頁區塊、中英對照及圖表來源均可追蹤。

**目前為轉製與校核中的版本，並未宣稱 5,829 頁已完成逐頁人工科學校核。** 收錄、機器翻譯、OCR、數值待核對及人工校核各自計算，網站「教材清冊」與 `docs/data/coverage.json` 顯示建置時的實際狀態。每頁、每段均保留來源及狀態。

## 學習功能

- 18 館完整教材目錄、先修建議和基礎教學；36 個概念包含定義、推導式、算例與適用邊界。
- 按原 PDF 頁序閱讀。電腦逐段中英雙欄、手機同段上下排列，可切換單語、調整字級及主題。
- 原版 PDF 檢視與放大；原圖和公式另有本地圖像，防止文字擷取破壞上下標或分數。
- 15 個可操作的模型：衰變、分離結晶、部分熔融、端元混合、等時線、酸鹼、碳酸鹽、飽和指數、活度、硝化、年代與深度、校正、釋光、槓桿法則、偏光。
- 可下載模型數據，每個模型有條件說明和理解檢查。
- 教材／概念搜尋及全部頁面中英內文搜尋。
- 閱讀位置、進度、收藏、筆記及錯題保存在目前瀏覽器。JSON 匯出／匯入會合併紀錄；不同裝置不會自動同步。
- 既有 53 章定年學互動全書保留為延伸教材，原網站不受影響。

## 本機離線使用

下載 Release 的離線 ZIP，解壓後雙擊 `啟動學習室.command`，或執行：

```sh
python3 launcher.py
```

開啟 `http://127.0.0.1:8766/`，保持終端機視窗開啟。需要 Python 3；不需要網路或付費 API。不要直接以 `file://` 開啟 index.html，因為瀏覽器會阻擋教材 JSON 的讀取。

固定使用同一個本機網址以保存瀏覽器進度。線上站與離線站屬不同來源，請透過學習紀錄 JSON 轉移筆記。

## 維護與建置

網站為 HTML／CSS／JavaScript 靜態檔，不需 npm 建置。`docs/` 是 GitHub Pages 的完整發布內容；從 `main` 的 `/docs` 發布。第三方前端元件全部本地打包。

教材清冊沿用既有的來源編號。轉製腳本讀取使用者的「地球化學」原始資料夾；執行前可在 `authoring/extract.py` 修改 `LIBRARY` 和舊清冊位置。OCR 與翻譯快取在忽略版本追蹤的 `authoring/work/`。

```sh
uv venv .venv --python python3
uv pip install --python .venv/bin/python -r requirements.txt
# 另需系統 Poppler（pdfinfo、pdftotext、pdftoppm）及 Tesseract 的 eng 模型。
.venv/bin/python authoring/extract_poppler.py
.venv/bin/python authoring/enrich.py
# 機器翻譯須另備相應的本機模型；不在網站執行。
.venv/bin/python authoring/translate_local.py
python3 authoring/reviewed_basics.py
python3 authoring/build.py
node authoring/check-models.mjs
python3 authoring/validate.py
```

`authoring/content/reviews.json` 是逐頁人工校核資料。每段綁定原文雜湊，來源改動時會拒絕套用舊校核；建置流程不會自動把機器翻譯升級為人工校核。

`authoring/translate.py` 是初始線上草稿工具，遇到持續限流會停止，不繞過限流。日常閱讀網站不會發送翻譯請求。

## 來源與驗證

來源、圖像、翻譯方法與第三方授權見 [ATTRIBUTIONS.md](ATTRIBUTIONS.md)。數值模型有參考算例、守恆與邊界條件檢查；來源驗證逐一比較 PDF 雜湊、頁序、區塊文字及靜態資產。

完整性驗證通過表示原教材頁面與區塊有被保留，不代表機器翻譯已通過語意或科學校核。全站完成條件仍是每頁內容與對應解說經過核對。
