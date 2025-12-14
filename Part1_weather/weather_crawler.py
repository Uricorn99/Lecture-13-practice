#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Part 1: CWA JSON -> parse -> SQLite (data.db)

資料集：F-A0010-001（教學使用）
下載 URL（老師提供 fileapi 形式）
https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001?Authorization=<APIKEY>&downloadType=WEB&format=JSON

⚠️ 這份資料 JSON 結構在不同資料集可能略有差異。
本程式採「容錯解析」策略：
- 先嘗試走常見的 records/location/weatherElement/time 結構
- 若找不到，會丟出清楚的錯誤提示，方便你改欄位鍵名

輸出資料表：weather
欄位：
- location (TEXT)
- start_time (TEXT)
- end_time (TEXT)
- min_temp (REAL)
- max_temp (REAL)
- description (TEXT)
"""

from __future__ import annotations

import argparse
import sqlite3
from typing import Any, Dict, List, Optional, Tuple
import requests


CWA_FILEAPI_URL = "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001"


def download_cwa_json(api_key: str, timeout: int = 30) -> Dict[str, Any]:
    params = {
        "Authorization": api_key,
        "downloadType": "WEB",
        "format": "JSON",
    }
    r = requests.get(CWA_FILEAPI_URL, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()


def _find_first_time_block(weather_element: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    times = weather_element.get("time")
    if isinstance(times, list) and times:
        return times[0]
    return None


def parse_weather_records(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    回傳 list[dict]：每筆包含 location, start_time, end_time, min_temp, max_temp, description
    """
    # 常見路徑：data["cwaopendata"]["dataset"]["locations"]["location"]...
    # 或：data["records"]["location"]...
    root = data
    for key_path in [
        ("cwaopendata", "dataset"),
        ("records",),
        ("dataset",),
    ]:
        cur = data
        ok = True
        for k in key_path:
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                ok = False
                break
        if ok:
            root = cur
            break

    # 找 locations/location
    locations = None
    if isinstance(root, dict):
        if "locations" in root and isinstance(root["locations"], dict):
            locations = root["locations"].get("location")
        if locations is None and "location" in root:
            locations = root.get("location")
    if locations is None:
        raise KeyError("找不到 locations/location，請先 print(JSON keys) 檢查資料結構")

    if not isinstance(locations, list):
        raise TypeError("location 節點不是 list，請檢查 JSON 結構")

    rows: List[Dict[str, Any]] = []

    for loc in locations:
        location_name = loc.get("locationName") or loc.get("name") or loc.get("location")
        if not location_name:
            continue

        elements = loc.get("weatherElement") or loc.get("weatherElementList") or []
        if not isinstance(elements, list):
            continue

        # 目標欄位：MinT / MaxT / Wx (天氣描述)
        min_t = None
        max_t = None
        wx = None
        start_time = None
        end_time = None

        for el in elements:
            el_name = el.get("elementName") or el.get("name")
            if not el_name:
                continue
            first = _find_first_time_block(el)
            if not first:
                continue

            st = first.get("startTime") or first.get("dataTime")
            et = first.get("endTime")
            param = first.get("parameter") or {}
            p_name = param.get("parameterName") if isinstance(param, dict) else None

            # 記錄時間（優先使用 MinT/MaxT 的 time block）
            if st and not start_time:
                start_time = st
            if et and not end_time:
                end_time = et

            if el_name in ("MinT", "MinTemp", "Tmin"):
                try:
                    min_t = float(p_name)
                except (TypeError, ValueError):
                    pass
            elif el_name in ("MaxT", "MaxTemp", "Tmax"):
                try:
                    max_t = float(p_name)
                except (TypeError, ValueError):
                    pass
            elif el_name in ("Wx", "WeatherDescription", "Description"):
                wx = p_name

        # 若資料集不是 36 小時預報，而是其他格式，可能沒有 MinT/MaxT/Wx，這裡就先跳過
        if min_t is None and max_t is None and wx is None:
            continue

        rows.append(
            {
                "location": str(location_name),
                "start_time": str(start_time) if start_time else "",
                "end_time": str(end_time) if end_time else "",
                "min_temp": min_t,
                "max_temp": max_t,
                "description": wx,
            }
        )

    if not rows:
        raise ValueError("解析結果為空：可能 JSON 結構/elementName 不符合此程式的預設，請改 parse 規則。")

    return rows


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS weather (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            start_time TEXT,
            end_time TEXT,
            min_temp REAL,
            max_temp REAL,
            description TEXT
        );
        """
    )
    conn.commit()
    conn.close()


def save_to_db(db_path: str, rows: List[Dict[str, Any]]) -> int:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("DELETE FROM weather;")  # 方便重跑
    cur.executemany(
        """
        INSERT INTO weather (location, start_time, end_time, min_temp, max_temp, description)
        VALUES (:location, :start_time, :end_time, :min_temp, :max_temp, :description);
        """,
        rows,
    )
    conn.commit()
    n = cur.rowcount
    conn.close()
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api-key", required=True, help="CWA API key (Authorization)")
    ap.add_argument("--db", default="data.db", help="SQLite DB path (default: data.db)")
    args = ap.parse_args()

    init_db(args.db)
    data = download_cwa_json(args.api_key)
    rows = parse_weather_records(data)
    n = save_to_db(args.db, rows)
    print(f"✅ 完成：寫入 {n} 筆到 {args.db} 的 weather 資料表")


if __name__ == "__main__":
    main()
