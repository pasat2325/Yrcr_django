from django.shortcuts import render
from django.http import StreamingHttpResponse,JsonResponse
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from myapp.models import tour_db
from pathlib import Path
import json, os, random

from .weather import get_weather_forecast
from .routes import find_best_routes, rank_routes
from .filter_place import filter_top_places
from .city_coords import CITY_COORDS

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "data" / "tour.json"

# 사용자의 취향 태그를 바탕으로 상위 20개의 관광지를를 선정한다.
def recommend_places(user_pref, top_n=20):
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        all_places = json.load(f)

    place_names = [place["place_name"] for place in all_places]
    qs = tour_db.objects.filter(place_name__in=place_names)
    in_out_map = {p.place_name: p.InOut for p in qs}
    coord_map = {p.place_name: (p.latitude, p.longtitude) for p in qs}
    top_places = filter_top_places(all_places, user_pref, in_out_map, top_n=top_n)
    for place in top_places:
        latlon = coord_map.get(place["place_name"])
        if latlon:
            place["latitude"], place["longtitude"] = latlon
    return top_places

# 5일간의 날씨 예측 데이터를 가져온다.
def filter_forecast_by_date_range(forecast_data, start_date, end_date):
    filtered = []
    for entry in forecast_data.get("list", []):
        dt = datetime.fromtimestamp(entry["dt"])
        if start_date.date() <= dt.date() <= end_date.date():
            filtered.append({
                "date": dt.strftime("%Y-%m-%d"),
                "time": dt.strftime("%H:%M"),
                "temp": entry["main"]["temp"],
                "weather": entry["weather"][0]["description"],
                "rain_prob": entry.get("pop", 0.0)
            })
    return filtered

@csrf_exempt
def index(request):
    if request.method != "POST":
        return render(request, "main/chatting_boxes.html")

    data = json.loads(request.body)
    user_msg = data.get("message", "")

    # 사용자 선택으로 교체 필요
    target_city = data.get("city", "광주")
    start_date_str = data.get("start_date", "2025-06-01")
    end_date_str   = data.get("end_date",   "2025-06-02")
    print(f"▶ 받은 날짜 범위: {start_date_str} ~ {end_date_str}")

    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_dt   = datetime.strptime(end_date_str,   "%Y-%m-%d")
    lat, lon = CITY_COORDS.get(target_city, (None, None))
    print(f"▶ 받은 날짜 범위: {start_dt} ~ {end_dt}")
    weather_summary = "날씨 정보를 불러올 수 없음"
    if not user_msg:
        return JsonResponse({"status": "ok", "message": "날짜만 저장됨"})

    
    try:
        forecast_raw = get_weather_forecast(lat, lon)
        filtered = filter_forecast_by_date_range(forecast_raw, start_dt, end_dt)
        lines = [
            f"{w['date']} {w['time']} / {w['temp']}°C / {w['weather']} / 강수확률 {int(w['rain_prob']*100)}%"
            for w in filtered
        ]
        if lines:
            weather_summary = "\n".join(lines)
    except Exception as e:
        print("날씨 에러:", e)

    # 사용자 선호 태그 (임시, 교체 필요)
    user_pref = ["가족과함께", "활기찬", "빡세게", "실내"]

    # 관광지 추천 및 후보 추출(20개)
    top_places = recommend_places(user_pref, top_n=20)
    CANDIDATES = [p["place_name"] for p in top_places]
    COORDS = {
        p["place_name"]: (p["latitude"], p["longtitude"]) for p in top_places
    }   


    # top_places: recommend_places() 결과 (길이 20)
    place_pool = [p["place_name"] for p in top_places]

    # 사용자가 20개 중 원하는 관광지를 뽑음. 지금은 랜덤, 나중에 사용자 선택으로 교체 필요
    k = random.randint(3, 5)
    picked_places = random.sample(place_pool, k)

    all_routes = find_best_routes(CANDIDATES, COORDS, r=4)
    ranked = rank_routes(all_routes, picked_places)
    #print(json.dumps(ranked[:10], ensure_ascii=False, indent=2))   
    
    # 상위 10개의 루트 조합
    TOP_N = 10
    route_candidates = [
        {
            "route_id": f"route_{i+1}",
            "places": list(r["best_order"]),
            "distance_km": round(r["best_distance"], 2),
            "match_cnt": r["match_cnt"],
            "score": round(r["score"], 2)
        }
        for i, r in enumerate(ranked[:TOP_N])
    ]

    # 프롬프트
    history = [
        {
            "role": "system",
            "content": (
                "너는 여행 일정을 짜주는 플래너야. 상위 후보 루트들 중에서 하나(route_id)를 선택하고, "
                "선택한 루트의 장소 순서를 바꾸지 않은 채 아침·점심·오후·저녁 4칸으로 배치해. "
                "각 칸마다 방문 시간대(예: 09:00~10:30)와 날씨 요약 문자열의 숫자(시각·기온·강수확률)를 포함해 1문장 이유를 작성해."
            )
        },
        {
            "role": "system",
            "content": (
                "※ 중요 1) 후보 JSON 외 장소를 쓰지 말 것. "
                "※ 중요 2) 선택한 route_id를 '추천 루트: route_n' 형식으로 첫 줄에 출력. "
                "※ 중요 3) 시간대는 24시 표기로 '시작~끝'. "
                "※ 중요 4) 기온 해석: 25°C 이상→'덥다', 15~24°C→'선선', 14°C 이하→'쌀쌀'."
            )
        },
        {"role": "system", "content": "사용자 취향 태그: 가족과함께, 활기찬, 빡세게 (필요할 때만 언급)"},
        {"role": "system", "content": f"날씨 요약:\n{weather_summary}"},
        {
            "role": "system",
            "content": "후보 루트 JSON:\n" + json.dumps(route_candidates, ensure_ascii=False, indent=2)
        },
        {
            "role": "user",
            "content": (
                "형식:\n"
                "추천 루트: route_n\n"
                "루트 선택 이유: (태그·날씨·거리 등 1~2문장)\n"
                "아침(시작~끝): 장소 - 이유(날씨 수치 포함)\n"
                "점심(시작~끝): 장소 - 이유(날씨 수치 포함)\n"
                "오후(시작~끝): 장소 - 이유(날씨 수치 포함)\n"
                "저녁(시작~끝): 장소 - 이유(날씨 수치 포함)"
            )
        }
    ]



    def generate():
        assistant_text = ""
        stream = client.chat.completions.create(
            model="gpt-4o",
            messages=history,
            stream=True,
        )
        for chunk in stream:
            if chunk.choices[0].delta.content:
                part = chunk.choices[0].delta.content
                assistant_text += part
                yield part

    return StreamingHttpResponse(generate(), content_type="text/plain")
