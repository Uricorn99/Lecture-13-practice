import sqlite3
import pandas as pd
import streamlit as st
from datetime import datetime

import folium
from streamlit_folium import st_folium

DB_PATH = "data.db"

# 縣市代表座標（足夠做 6 成版地圖）
CITY_COORDS = {
    "臺北市": (25.0330, 121.5654),
    "新北市": (25.0120, 121.4657),
    "桃園市": (24.9937, 121.2969),
    "臺中市": (24.1477, 120.6736),
    "臺南市": (22.9997, 120.2270),
    "高雄市": (22.6273, 120.3014),
    "基隆市": (25.1276, 121.7392),
    "新竹市": (24.8138, 120.9675),
    "新竹縣": (24.8387, 121.0177),
    "苗栗縣": (24.5602, 120.8214),
    "彰化縣": (24.0685, 120.5575),
    "南投縣": (23.9609, 120.9719),
    "雲林縣": (23.7092, 120.4313),
    "嘉義市": (23.4801, 120.4491),
    "嘉義縣": (23.4518, 120.2555),
    "屏東縣": (22.5519, 120.5488),
    "宜蘭縣": (24.7021, 121.7378),
    "花蓮縣": (23.9872, 121.6015),
    "臺東縣": (22.7583, 121.1444),
    "澎湖縣": (23.5710, 119.5794),
    "金門縣": (24.4327, 118.3186),
    "連江縣": (26.1605, 119.9499),
}

def load_data(db_path: str) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        "SELECT id, location, start_time, end_time, min_temp, max_temp, description FROM weather",
        conn
    )
    conn.close()
    # 轉日期時間（你的資料格式像 2025/12/14 06:00）
    df["start_time"] = pd.to_datetime(df["start_time"], errors="coerce")
    df["end_time"] = pd.to_datetime(df["end_time"], errors="coerce")
    return df

def temp_color(t: float) -> str:
    # 簡單配色，越熱越紅，越冷越藍
    if pd.isna(t): 
        return "gray"
    if t >= 28: 
        return "red"
    if t >= 24: 
        return "orange"
    if t >= 20: 
        return "green"
    if t >= 16: 
        return "blue"
    return "purple"

st.set_page_config(page_title="一週農業氣象預報 + 農業積溫資料", layout="wide")

st.title("🌤️ 一週農業氣象預報 + 農業積溫資料（SQLite）")

# 重新載入按鈕（做出老師那種感覺）
if st.button("🔄 重新載入資料"):
    st.cache_data.clear()

@st.cache_data(show_spinner=False)
def get_df():
    return load_data(DB_PATH)

df = get_df()

if df.empty:
    st.error("資料庫沒有資料，請先執行 weather_crawler.py 產生 data.db")
    st.stop()

st.success(f"✅ 已載入 {len(df)} 筆記錄")

# ============ Sidebar 篩選 ============
st.sidebar.header("篩選條件")

# 日期範圍（用 start_time）
min_dt = df["start_time"].min()
max_dt = df["start_time"].max()

# ===== 日期篩選（安全版）=====
if pd.isna(min_dt) or pd.isna(max_dt):
    st.sidebar.warning("⚠️ 無法解析時間格式，日期篩選停用")
    df_filtered = df.copy()

elif min_dt == max_dt:
    # 只有單一時間點（你的狀況）
    st.sidebar.info(f"📅 資料日期：{min_dt.strftime('%Y-%m-%d %H:%M')}")
    df_filtered = df.copy()

else:
    date_range = st.sidebar.slider(
        "選擇日期範圍",
        min_value=min_dt.to_pydatetime(),
        max_value=max_dt.to_pydatetime(),
        value=(min_dt.to_pydatetime(), max_dt.to_pydatetime()),
        format="YYYY-MM-DD HH:mm"
    )
    start_sel, end_sel = date_range
    df_filtered = df[
        (df["start_time"] >= start_sel) &
        (df["start_time"] <= end_sel)
    ].copy()

# 地區篩選
locations = ["全部地區"] + sorted(df["location"].dropna().unique().tolist())
loc_sel = st.sidebar.selectbox("選擇地區", locations)
if loc_sel != "全部地區":
    df_filtered = df_filtered[df_filtered["location"] == loc_sel].copy()

show_table = st.sidebar.checkbox("顯示資料表", value=True)

# ============ Main Layout ============
left, right = st.columns([3, 1], gap="large")

# ------- 地圖 -------
with left:
    st.subheader("🗺️ 互動式天氣地圖")

    # 台灣中心
    m = folium.Map(location=[23.7, 121.0], zoom_start=7, tiles="OpenStreetMap")

    # 用 max_temp 當顏色依據（你也可改成 min_temp）
    for _, row in df_filtered.iterrows():
        loc = row["location"]
        if loc not in CITY_COORDS:
            continue
        lat, lon = CITY_COORDS[loc]
        tmax = row["max_temp"]
        tmin = row["min_temp"]
        desc = row.get("description", "")
        st_time = row["start_time"]
        ed_time = row["end_time"]

        popup = folium.Popup(
            f"""
            <b>{loc}</b><br/>
            時間：{st_time} ~ {ed_time}<br/>
            最低溫：{tmin} °C<br/>
            最高溫：{tmax} °C<br/>
            天氣：{desc}
            """,
            max_width=300
        )
        folium.CircleMarker(
            location=[lat, lon],
            radius=10,
            color=temp_color(tmax),
            fill=True,
            fill_color=temp_color(tmax),
            fill_opacity=0.8,
            popup=popup
        ).add_to(m)

    st_folium(m, width=900, height=520)

    if show_table:
        st.subheader("📋 天氣資料表（從 SQLite 讀取）")
        st.dataframe(df_filtered, use_container_width=True)

# ------- 摘要統計 -------
with right:
    st.subheader("📌 摘要統計")

    if df_filtered.empty:
        st.warning("目前篩選條件下沒有資料")
    else:
        # 用 max_temp/min_temp 做摘要
        max_temp = pd.to_numeric(df_filtered["max_temp"], errors="coerce").max()
        min_temp = pd.to_numeric(df_filtered["min_temp"], errors="coerce").min()
        avg_max = pd.to_numeric(df_filtered["max_temp"], errors="coerce").mean()
        avg_min = pd.to_numeric(df_filtered["min_temp"], errors="coerce").mean()

        st.metric("最高溫", f"{max_temp:.1f} °C" if pd.notna(max_temp) else "N/A")
        st.metric("最低溫", f"{min_temp:.1f} °C" if pd.notna(min_temp) else "N/A")

        st.markdown("---")
        st.write(f"平均最高溫：{avg_max:.1f} °C" if pd.notna(avg_max) else "平均最高溫：N/A")
        st.write(f"平均最低溫：{avg_min:.1f} °C" if pd.notna(avg_min) else "平均最低溫：N/A")
        st.write(f"目前筆數：{len(df_filtered)}")

st.caption("資料來源：中央氣象署 CWA（F-A0010-001）/ 本頁示範以 SQLite 作為資料儲存。")
