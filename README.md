# Lecture 13 作業（資料爬蟲 + SQLite + Streamlit）

本資料夾包含兩個部分的完整原始碼：

- Part 1：中央氣象署（CWA）JSON → 解析 → SQLite（data.db）→ Streamlit 顯示
- Part 2：ssr1.scrape.center 電影網站（10頁）→ 解析 → movie.csv

> 注意：我在這個環境無法直接連外下載資料，因此 `data.db` 與 `movie.csv` 需要你在本機執行爬蟲後產生。
> 下面提供一鍵執行方式與你需要截圖的 Streamlit 畫面。

---

## 1) 安裝套件

```bash
pip install -r requirements.txt
```

---

## 2) Part 1：下載 CWA JSON 並寫入 SQLite

### (A) 直接跑爬蟲並產生 data.db

```bash
python weather_crawler.py --api-key "CWA-1FFDDAEC-161F-46A3-BE71-93C32C52829F" --db data.db
```

### (B) 開啟 Streamlit 顯示資料（並截圖）

```bash
streamlit run streamlit_app.py
```

你要交的 screenshot 請包含：
- Streamlit 介面
- 顯示 `weather` 資料表的表格（DataFrame）

---

## 3) Part 2：爬取電影網站 10 頁並輸出 movie.csv

```bash
python movie_crawler.py --pages 10 --out movie.csv
```

---

## 檔案說明

- `weather_crawler.py`：抓 CWA JSON，解析出欄位後寫入 SQLite
- `streamlit_app.py`：從 SQLite 讀取 weather 資料表並顯示
- `movie_crawler.py`：爬取 10 頁電影資料並輸出 CSV
- `requirements.txt`：所需套件
