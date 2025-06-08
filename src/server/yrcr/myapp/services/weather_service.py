import requests
import os
import pytz
from datetime import datetime

def get_weather_forecast(lat, lon):
    api_key = os.getenv("OPENWEATHERMAP_API_KEY")
    url = (
        f"https://api.openweathermap.org/data/2.5/forecast?"
        f"lat={lat}&lon={lon}&appid={api_key}&units=metric&lang=en"
    )
    response = requests.get(url)
    return response.json()

def make_weather_map(forecast_raw, ordered_places, date_str):
    """
    forecast_raw: OpenWeather 5일 예보 JSON
    ordered_places: ["장소A", "장소B", "장소C", "장소D"] (4개)
    date_str: "YYYY-MM-DD" (예: "2025-06-07") → 한국 현지 기준 날짜
    
    이 함수는 주어진 날짜(date_str)의 아침(09시), 점심(12시), 오후(15시), 저녁(18시) 예보만
    골라서 ordered_places 순서에 따라 매핑한 딕셔너리를 반환합니다.
    """

    # 1) UTC→KST 변환을 위해 tz 객체 준비
    tz_utc = pytz.UTC
    tz_kst = pytz.timezone("Asia/Seoul")

    # 2) date_str → datetime.date 객체 (한국 현지 날짜)
    target_date_kst = datetime.strptime(date_str, "%Y-%m-%d").date()

    # 3) 슬롯별 시각 (한국 현지 기준)
    slot_hours_kst = {
        "아침": 9,
        "점심": 12,
        "오후": 15,
        "저녁": 18,
    }

    # 4) 해당 날짜 & 해당 시각 예보만 골라 dt_map_kst에 저장
    #    dt_map_kst: { 9: {"temp":..., "pop":...}, 12: {...}, 15: {...}, 18: {...} }
    dt_map_kst = {}
    for entry in forecast_raw.get("list", []):
        # entry["dt_txt"] 예: "2025-06-07 03:00:00" (UTC 기준)
        dt_utc_naive = datetime.strptime(entry["dt_txt"], "%Y-%m-%d %H:%M:%S")
        dt_utc = tz_utc.localize(dt_utc_naive)
        dt_kst = dt_utc.astimezone(tz_kst)

        if dt_kst.date() != target_date_kst:
            continue

        hour_kst = dt_kst.hour
        if hour_kst in slot_hours_kst.values():
            dt_map_kst[hour_kst] = {
                "temp": entry["main"]["temp"],
                "pop": entry.get("pop", 0.0)
            }

    # 5) ordered_places 순서에 맞춰 “아침→점심→오후→저녁” 예보를 매핑
    label_map = ["아침", "점심", "오후", "저녁"]
    weather_map = {}

    for i, place in enumerate(ordered_places):
        if i < len(label_map):
            label = label_map[i]
        else:
            label = f"{i+1}번째 일정"

        # 한국 현지 시각(hour)
        hour_required = slot_hours_kst.get(label, 12)

        if hour_required in dt_map_kst:
            temp = dt_map_kst[hour_required]["temp"]
            pop  = dt_map_kst[hour_required]["pop"]
        else:
            # 해당 시각 예보가 없으면 fallback(22°C, pop=0)
            temp, pop = 22.0, 0.0

        # 온도 해석
        if temp >= 25:
            desc = "더운 날씨"
        elif temp >= 15:
            desc = "선선한 날씨"
        else:
            desc = "쌀쌀한 날씨"

        weather_map[place] = f"{desc}({round(temp)}°C, 강수 확률: {int(pop * 100)}%)"

    return weather_map

# 관광지별 날씨 매핑
def get_place_weather_map(top_places, forecast_raw, date_str):

    place_map = {}
    target_entry = None

    # 1) date_str → datetime.date 객체
    target_date = datetime.strptime(date_str, "%Y-%m-%d").date()

    for entry in forecast_raw.get("list", []):

        dt_utc = datetime.strptime(entry["dt_txt"], "%Y-%m-%d %H:%M:%S")

        if entry.get("dt_txt", "").startswith(f"{date_str} 03:00:00"):
            target_entry = entry
            break

    # 2) 만약 해당 날짜 UTC 03:00 예보가 없으면 fallback
    if target_entry is None and forecast_raw.get("list"):
        # 그냥 첫 번째 리스트로 대체
        target_entry = forecast_raw["list"][0]

    # 3) 온도/설명/강수확률 뽑기
    if target_entry:
        temp = target_entry["main"]["temp"]
        desc = target_entry["weather"][0]["description"]
        pop  = int(target_entry.get("pop", 0) * 100)
        summary = f"{round(temp)}°C / {desc} / 강수 {pop}%"
    else:
        summary = "날씨 정보 없음"

    # 4) 후보 20곳 모두에 동일하게 매핑
    for p in top_places:
        place_map[p["place_name"]] = summary

    return place_map


def get_simple_weather(forecast_raw, date_str, rain_threshold = 0.1, hot_threshold = 28.0):

    # pop -> probability of precipitation : 강수확률 0.0 ~ 1.0
    pops = []

    # 기온
    temps = []

    # 특정 date의 모든 예보를 가져와서, 강수확률 평균을 낸 뒤, rain_threshold 보다 강수확률 평균이 높다면
    # 해당 date의 simple weather -> 비
    for entry in forecast_raw.get("list", []):
        if entry["dt_txt"].startswith(date_str):
            temps.append(entry["main"]["temp"])
            pops.append(entry.get("pop", 0.0))
    
    # 강수->확률은 평균
    avg_pop = sum(pops) / len(pops) if pops else 0.0

    # 기온->최고 기온 (잠깐이라도 폭염이 있다면 더운 날로 간주함.)
    max_temp = max(temps) if temps else 0.0
    if avg_pop  >= rain_threshold:
        return "비"
    if max_temp >= hot_threshold:
        return "더운 날씨"
    return "맑음"

def get_slot_weather(forecast_raw: dict, date_str: str) -> dict:
    """
    OpenWeatherMap 5일 예보(forecast_raw)에서 지정 일(date_str)의
    아침/점심/오후/저녁 슬롯별 날씨 요약을 반환한다.

    Args:
        forecast_raw (dict): OpenWeatherMap 5일 예보 JSON
        date_str (str): 'YYYY-MM-DD' 형식의 날짜 문자열

    Returns:
        dict: {
            "아침": "맑음, 22.3°C, 강수 0%",
            "점심": "소나기, 28.1°C, 강수 60%",
            "오후": "구름많음, 26.5°C, 강수 20%",
            "저녁": "비, 23.2°C, 강수 80%"
        }
    """
    SLOT_RANGES = {
    "아침": ("09:00", "11:00"),
    "점심": ("12:00", "14:00"),
    "오후": ("15:00", "17:00"),
    "저녁": ("18:00", "20:00"),
    }
    
    slot_weather = {}

    for slot, (start_time, end_time) in SLOT_RANGES.items():
        start_dt = datetime.strptime(f"{date_str} {start_time}", "%Y-%m-%d %H:%M")
        end_dt   = datetime.strptime(f"{date_str} {end_time}", "%Y-%m-%d %H:%M")

        temps = []
        pops  = []
        descs = []

        for entry in forecast_raw.get("list", []):
            entry_dt = datetime.fromtimestamp(entry["dt"])
            if start_dt <= entry_dt <= end_dt:
                temps.append(entry["main"]["temp"])
                pops.append(entry.get("pop", 0) * 100)
                descs.append(entry["weather"][0]["main"])

        if temps:
            avg_temp    = sum(temps) / len(temps)
            avg_pop     = sum(pops) / len(pops)
            common_desc = max(set(descs), key=descs.count)
            slot_weather[slot] = f"{common_desc}, {avg_temp:.1f}°C, 강수 {avg_pop:.0f}%"
        else:
            slot_weather[slot] = "정보없음"

    return slot_weather