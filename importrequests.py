import requests
import pandas as pd
import argparse
from pathlib import Path
import time
import requests

def fetch_openmeteo_14day(lat: float, lon: float) -> dict:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "auto",
        "forecast_days": 14,
        "temperature_unit": "celsius",
        # daily：溫度 + UVI
        "daily": (
        "temperature_2m_max,"
        "temperature_2m_min,"
        "temperature_2m_mean,"
        "uv_index_max,"
        "sunshine_duration"),
        # hourly：只用來算 daily 濕度（不輸出）
        "hourly": "relative_humidity_2m",
    }
    for attempt in range(5):
        try:
            r = requests.get(url, params=params, timeout=30)

            # 專治 Open-Meteo 偶發錯誤
            if r.status_code in (429, 502, 503, 504):
                raise requests.exceptions.HTTPError(
                    f"HTTP {r.status_code} from Open-Meteo"
                )

            r.raise_for_status()
            return r.json()

        except Exception as e:
            if attempt == 4:
                raise
            wait = 2 ** attempt
            print(f"[WARN] Open-Meteo retry {attempt+1}/5 after {wait}s: {e}")
            time.sleep(wait)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--outdir", default=".", help="Excel 輸出資料夾")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # === 中壢固定座標 ===
    lat = 24.9530
    lon = 121.2250
    print(f"使用中壢座標：lat={lat}, lon={lon}")

    data = fetch_openmeteo_14day(lat, lon)

    daily = data.get("daily", {})
    hourly = data.get("hourly", {})

    if "time" not in daily:
        raise RuntimeError("API 回傳缺少 daily.time")
    if "relative_humidity_2m" not in hourly:
        raise RuntimeError("API 回傳缺少 hourly.relative_humidity_2m")

    # === daily 基本表 ===
    dates = pd.to_datetime(daily["time"])

    df_daily = pd.DataFrame({
        "日期": dates,
        "最高溫(°C)": daily["temperature_2m_max"],
        "最低溫(°C)": daily["temperature_2m_min"],
        "平均氣溫(°C)": daily["temperature_2m_mean"],
        "UVI(最大)": daily["uv_index_max"],          # NEW
        "日照時數(hr)": [round(s / 3600, 2) if s is not None else None
                   for s in daily["sunshine_duration"]],    
    })

    # === hourly 濕度 → daily 平均 ===
    h_time = pd.to_datetime(hourly["time"])
    h_rh = pd.Series(hourly["relative_humidity_2m"], dtype="float")

    df_h = pd.DataFrame({
        "dt": h_time,
        "rh": h_rh
    })
    df_h["日期"] = df_h["dt"].dt.floor("D")

    df_rh_daily = (
        df_h.groupby("日期", as_index=False)["rh"]
        .mean()
        .rename(columns={"rh": "濕度(日平均,%)"})
    )

    # === 合併 ===
    df = df_daily.merge(df_rh_daily, on="日期", how="left")

    # === 日期顯示格式 ===
    # WSL / Linux
    df["日期"] = df["日期"].dt.strftime("%-m/%-d")
    # Windows 原生 Python 請改成 "%m/%d"

    # === 檔名加日期區間 ===
    start_mmdd = dates[0].strftime("%m%d")
    end_mmdd = dates[-1].strftime("%m%d")
    filename = f"中壢_14天天氣預報_{start_mmdd}-{end_mmdd}.xlsx"

    outpath = outdir / filename
    df.to_excel(outpath, index=False)

    print(f"已輸出：{outpath}")
    print(df.to_string(index=False))
    
    # === 額外輸出澆水排程程式專用 CSV ===
    csv_filename = f"中壢_14天天氣預報_{start_mmdd}-{end_mmdd}.csv"
    csv_path = outdir / csv_filename
    df_csv = pd.DataFrame({
        "date":    dates.strftime("%-m月%-d日"),
        "均溫":    daily["temperature_2m_mean"],
        "日照時數": [round(s / 3600, 2) if s is not None else None
                    for s in daily["sunshine_duration"]],
        "相對溼度": df_rh_daily["濕度(日平均,%)"].values,
    })
    df_csv.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"已輸出：{csv_path}")

    print(df.to_string(index=False))

if __name__ == "__main__":
    main()
