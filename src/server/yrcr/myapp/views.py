from django.shortcuts import render
from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from myapp.models import tour_db
from pathlib import Path
import json, os, random, re

from .weather import get_weather_forecast
from .routes import find_best_routes, rank_routes
from .filter_place import filter_top_places
from .city_coords import CITY_COORDS
from .food import select_food


load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "data" / "tour.json"

"""
def select_food(latitude, longtitude,s_place_name):
    
    url = "https://dapi.kakao.com/v2/local/search/category.json"
    headers = {
        "Authorization": "KakaoAK db898909015606a699e8d7f3ef616d5e"
    }
    params = {
        "category_group_code": "FD6",
        "y": latitude,
        "x": longtitude,
        "radius": 10000,
        "sort": "distance",
        "size": 5
    }
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    data = resp.json()  # 원본 JSON

    food = []
    for doc in data.get("documents", []):
        food.append({
            "name":     doc.get("place_name"),
            "url":      doc.get("place_url"),
            "standard": s_place_name
        })

    return food
"""


def stream_response(text):
    def generate():
        yield text
    return StreamingHttpResponse(generate(), content_type="text/plain")

# 사용자의 취향 태그를 바탕으로 상위 20개의 관광지를 선정한다.
def recommend_places(user_pref, top_n=20):
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        all_places = json.load(f)

    place_names = [place["place_name"] for place in all_places]
    qs = tour_db.objects.filter(place_name__in=place_names)
    in_out_map = {p.place_name: p.InOut for p in qs}
    coord_map = {p.place_name: (p.latitude, p.longtitude) for p in qs}

    PLACEHOLDER_IMG = "https://placehold.co/120x80?text=No+Image"
    image_map  = {p["place_name"]: p.get("image_path") for p in all_places}
    top_places = filter_top_places(all_places, user_pref, in_out_map, top_n=top_n)
    foods=[]       
    for place in top_places:
        latlon = coord_map.get(place["place_name"])
        if not latlon:
            continue
        place["latitude"], place["longtitude"] = latlon
        foods.append(select_food(place["latitude"], place["longtitude"],place["place_name"]))
        img = image_map.get(place["place_name"]) or PLACEHOLDER_IMG
        place["image_path"] = img
    return top_places,foods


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
    target_city = data.get("city", "광주")
    start_date_str = data.get("start_date")
    end_date_str = data.get("end_date")
    user_pref        = data.get("user_pref", [])

    # 날짜 미선택 시 텍스트 안내
    if not start_date_str or not end_date_str:
        return stream_response("여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.")

    # ---------- ① 태그 확정 단계 ----------
    if not user_pref:        # 아직 태그가 없으면 → 추출 모드
        if not user_msg.strip():
            return stream_response("추천을 위해 선호하는 여행 스타일을 알려주세요! 원하는 분위기를 입력하면, 인공지능이 자동으로 선호 태그를 추출합니다!")
        
    # ----- GPT 태그 추출 파트 (변경 없음) -----
    tag_prompt = [
        {
            "role": "system",
            "content": (
                "사용자의 문장에서 여행 선호 태그를 최대한 정확히 추출해줘.\n"
                "단, 반드시 아래 리스트 안에서만 골라야 해:\n"
            "[\"감성\", \"조용한\", \"활기찬\", \"인스타감성\", \"전통적인\", \"현대적인\", \"힐링\", "
            "\"실내\", \"실외\", \"혼자가기좋은\", \"데이트코스\", \"가족과함께\", "
            "\"실내/외\", \"오락\", \"레저/스포츠\", \"자연관광\", \"문화시설\", "
            "\"역사/유적지\", \"음식\"]\n\n"
            "사용자가 직접 태그 이름을 언급하지 않아도, 문장의 **의도나 분위기를 유추해서** 가장 적절한 태그들을 뽑아줘.\n"
            "반드시 리스트 형식으로만 반환해줘."
            )
        },
        {"role": "user", "content": user_msg}
    ]
    tag_response = client.chat.completions.create(
        model="gpt-4o",
        messages=tag_prompt
    )
    tag_raw = tag_response.choices[0].message.content
    try:
        user_pref = json.loads(tag_raw)
    except:
        return stream_response("태그를 정확히 이해하지 못했어요. 한 번 더 명확하게 입력해 주세요! 예: '감성적이고 실내 활동을 좋아해요'")

    if not user_pref or not isinstance(user_pref, list):
        return stream_response("태그를 정확히 추출하지 못했어요. 😥 조금 더 구체적으로 입력해 주세요. 예: '자연 풍경을 좋아하고, 활동적인 걸 원해요'")

    
    # ----- 날짜·날씨·후보 루트 계산 (원본과 동일) -----
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date_str, "%Y-%m-%d")
    lat, lon = CITY_COORDS.get(target_city, (None, None))
    print(user_pref)
    weather_summary = "날씨 정보를 불러올 수 없음"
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

    top_places, foods = recommend_places(user_pref, top_n=20)
    ##top_places= recommend_places(user_pref, top_n=20)
    CANDIDATES = [p["place_name"] for p in top_places]
    COORDS = {p["place_name"]: (p["latitude"], p["longtitude"]) for p in top_places}

    """
    place_pool = [p["place_name"] for p in top_places]
    k = random.randint(3, 5)
    picked_places = random.sample(place_pool, k)
    """
    all_routes = find_best_routes(CANDIDATES, COORDS, r=4)
    ranked = rank_routes(all_routes)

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

    # ---------- GPT 일정 생성 ----------
    history = [
        {
            "role": "system",
            "content": (
                "너는 여행 일정을 짜주는 플래너야. 상위 후보 루트들 중에서 하나(route_id)를 선택하고, "
                "선택한 루트의 장소 순서를 바꾸지 않은 채 아침,점심,오후,저녁 4칸으로 배치해. "
                "각 칸마다 방문 시간대(예: 09:00~10:30)와 날씨 요약 문자열의 숫자(시각·기온·강수확률)를 포함해 1~2문장 이유를 작성해."  
            )
        },
        {
            "role": "system",
            "content": (
                "※ 중요 1) 후보 JSON 외 장소를 쓰지 말 것. "
                "※ 중요 2) 선택한 route_id를 '추천 루트: route_n' 형식으로 첫 줄에 출력. "
                "※ 중요 3) 시간대는 24시 표기로 '시작~끝'. "
                "※ 중요 4) 기온 해석: 25°C 이상: '더운 날씨', 15°C 이상 ~24°C 이하: '선선한 날씨', 14°C 이하: '쌀쌀한 날씨'."
            )
        },
        {"role": "system", "content": f"사용자 취향 태그: {', '.join(user_pref)} (필요할 때만 언급)"},
        {"role": "system", "content": f"날씨 요약:\n{weather_summary}"},
        {"role": "system", "content": "후보 루트 JSON:\n" + json.dumps(route_candidates, ensure_ascii=False, indent=2)}]

    # === 수정 사항: 모델이 **순수 JSON**만 내놓도록 강제 =========
    history.append({
        "role":"system",
        "content":(
        "반드시 아래 스키마 그대로 JSON만 반환해.\n"
        '{\n'
        '  "route_id":"route_n",\n'
        '  "reason":"루트 선택 이유 1~2문장",\n'
        '  "slots":[\n'
        '    {"label":"아침","time":"09:00~10:30","place":"무등산",'
        '     "weather":"선선한 날씨(21.7°C, 0%)",'
        '     "reason":"아침 고요한 시간을 느끼기 좋다",'
        '     "image":""}\n'
        '    …\n'
        '  ]\n'
        '}'
        )
    })

    # === 수정 사항: 스트리밍 X, response_format=json_object =====
    completion = client.chat.completions.create(
        model="gpt-4o",
        messages=history,
        response_format={"type": "json_object"}  
    )
    # === 수정 사항 끝 ===========================================

    # === 수정 사항: JSON 파싱 & 응답 ============================
    try:
        schedule = json.loads(completion.choices[0].message.content)
    except json.JSONDecodeError:
        return JsonResponse({"status": "error", "msg": "GPT JSON 파싱 실패"}, status=500)

    return JsonResponse({
        "status": "schedule_generated",
        "schedule": schedule
    })
    # === 수정 사항 끝 ===========================================
"""
@csrf_exempt
def index(request):
    if request.method != "POST":
        return render(request, "main/chatting_boxes.html")

    data = json.loads(request.body)
    user_msg = data.get("message", "")
    target_city = data.get("city", "광주")
    start_date_str = data.get("start_date")
    end_date_str = data.get("end_date")
    user_pref = []

    if not start_date_str or not end_date_str:
        return stream_response("여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.")

    if not user_msg:
        return stream_response("추천을 위해 선호하는 여행 스타일을 알려주세요! 원하는 분위기를 입력하면, 인공지능이 자동으로 선호 태그를 추출합니다!")
    
    tag_prompt = [
    {
        "role": "system",
        "content": (
            "사용자의 문장에서 여행 선호 태그를 최대한 정확히 추출해줘.\n"
            "단, 반드시 아래 리스트 안에서만 골라야 해:\n"
            "[\"감성\", \"조용한\", \"활기찬\", \"인스타감성\", \"전통적인\", \"현대적인\", \"힐링\", "
            "\"실내\", \"실외\", \"혼자가기좋은\", \"데이트코스\", \"가족과함께\", "
            "\"실내/외\", \"오락\", \"레저/스포츠\", \"자연관광\", \"문화시설\", "
            "\"역사/유적지\", \"음식\"]\n\n"
            "사용자가 직접 태그 이름을 언급하지 않아도, 문장의 **의도나 분위기를 유추해서** 가장 적절한 태그들을 뽑아줘.\n"
            "반드시 리스트 형식으로만 반환해줘."
        )
    },
    {"role": "user", "content": user_msg}
    ]

    tag_response = client.chat.completions.create(
        model="gpt-4o",
        messages=tag_prompt
    )
    tag_raw = tag_response.choices[0].message.content

    try:
        user_pref = json.loads(tag_raw)
    except:
        return stream_response("태그를 정확히 이해하지 못했어요. 한 번 더 명확하게 입력해 주세요! 예: '감성적이고 실내 활동을 좋아해요'")

    if not user_pref or not isinstance(user_pref, list):
        return stream_response("태그를 정확히 추출하지 못했어요. 😥 조금 더 구체적으로 입력해 주세요. 예: '자연 풍경을 좋아하고, 활동적인 걸 원해요'")
    

    return JsonResponse({
    "status": "tag_confirmed",
    "user_pref": user_pref,
    "message": "선호 태그가 반영되었습니다! 😊"
    })
    
    print(user_pref)

    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date_str, "%Y-%m-%d")
    lat, lon = CITY_COORDS.get(target_city, (None, None))
    print(f"▶ 받은 날짜 범위: {start_dt} ~ {end_dt}")

    weather_summary = "날씨 정보를 불러올 수 없음"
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

    top_places = recommend_places(user_pref, top_n=20)
    CANDIDATES = [p["place_name"] for p in top_places]
    COORDS = {p["place_name"]: (p["latitude"], p["longtitude"]) for p in top_places}

    place_pool = [p["place_name"] for p in top_places]
    k = random.randint(3, 5)
    picked_places = random.sample(place_pool, k)

    all_routes = find_best_routes(CANDIDATES, COORDS, r=4)
    ranked = rank_routes(all_routes, picked_places)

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

    history = [
        {
            "role": "system",
            "content": (
                "너는 여행 일정을 짜주는 플래너야. 상위 후보 루트들 중에서 하나(route_id)를 선택하고, "
                "선택한 루트의 장소 순서를 바꾸지 않은 채 아침,점심,오후,저녁 4칸으로 배치해. "
                "각 칸마다 방문 시간대(예: 09:00~10:30)와 날씨 요약 문자열의 숫자(시각·기온·강수확률)를 포함해 1~2문장 이유를 작성해."
            )
        },
        {
            "role": "system",
            "content": (
                "※ 중요 1) 후보 JSON 외 장소를 쓰지 말 것. "
                "※ 중요 2) 선택한 route_id를 '추천 루트: route_n' 형식으로 첫 줄에 출력. "
                "※ 중요 3) 시간대는 24시 표기로 '시작~끝'. "
                "※ 중요 4) 기온 해석: 25°C 이상: '더운 날씨', 15°C 이상 ~24°C 이하: '선선한 날씨', 14°C 이하: '쌀쌀한 날씨'."
            )
        },
        {"role": "system", "content": f"사용자 취향 태그: {', '.join(user_pref)} (필요할 때만 언급)"},
        {"role": "system", "content": f"날씨 요약:\n{weather_summary}"},
        {"role": "system", "content": "후보 루트 JSON:\n" + json.dumps(route_candidates, ensure_ascii=False, indent=2)},
        {
            "role": "user",
            "content": (
                "형식:\n"
                "추천 루트: route_n\n"
                "루트 선택 이유: (태그,날씨,거리 등 1~2문장)\n"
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
"""