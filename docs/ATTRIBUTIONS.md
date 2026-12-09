# 來源、翻譯與第三方元件

來源清冊為 `docs/data/catalogue.json`，含 210 個原始路徑、198 份獨立 PDF 的 SHA-256、歸屬學科及頁數。各教材原文、圖像與授權聲明保留於原 PDF，權利屬各原作者與出版者。未因整合進本站而改變原教材授權。

OpenStax Chemistry（2015）：Rice University／OpenStax，教材內容依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。本站繁體中文為翻譯改作；原文和中文分欄呈現，未修改原 PDF。來源為使用者提供的同版教材。其他教材依各自原始聲明使用，不授予額外再散布權利。

逐頁原文透過 Poppler 擷取；449 頁低文字量頁面另以 Tesseract 英文 OCR 處理。機器翻譯草稿使用 Google Translate（en → zh-TW）或本機 Argos Translate 英文至繁體中文模型；每段保留引擎及校核狀態。機器翻譯不等於人工科學校核。

基礎概念、教學算例、互動模型與網站介面為另行撰寫。所有無明確觀測來源的數值均為教學情境，模型各附假設、單位與適用邊界。

## 第三方軟體

- KaTeX：MIT，見 `docs/assets/vendor/katex/KaTeX-LICENSE.txt`。
- PDF.js 4.10.38：Mozilla Foundation，Apache 2.0，版權聲明保留於程式檔首；[上游專案](https://github.com/mozilla/pdf.js)。
- Tesseract：Apache 2.0，僅用於本機轉製，不隨網站執行。
- Poppler：GPL，僅用於本機轉製，不隨網站散布。
- Argos Translate 模型與 CTranslate2：僅用於本機產生機器翻譯草稿，網站不下載或執行模型；保留模型原附授權文件於本機模型資料夾。

## 延伸定年教材

`docs/extended/geochronology.html` 為既有「同位素定年學互動學習全書」的自含式版本；來源、公開觀測與示意模型的說明保留於該教材最後一章及既有儲存庫。
