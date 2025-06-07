from django.shortcuts import render
from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime, timedelta
from dotenv import load_dotenv
from openai import OpenAI
from myapp.models import tour_db
from pathlib import Path
from collections import defaultdict
import json, os, random

from .weather        import get_weather_forecast, make_weather_map, get_place_weather_map, get_simple_weather
from .routes         import find_best_routes
from .filter_place   import filter_top_places
from .city_coords    import CITY_COORDS
from .food           import select_food
from .system_prompt import build_system_prompt

# 관광지 추천 시 기본으로 선택할 상위 장소의 개수
DEFAULT_TOP_PLACES_COUNT = 10
#TOP_POOL = 60

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
BASE_DIR  = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "data" / "tour.json"
#관광지 주변 식당 캐싱
food_cache = {}

#tour.json 캐싱
with open(BASE_DIR / "data" / "tour.json", encoding="utf-8") as f:
    ALL_PLACES_CACHE: list[dict] = json.load(f)


def stream_response(text):
    def generate():
        yield text
    return StreamingHttpResponse(generate(), content_type="text/plain")
# 5일 예보 중 날짜 범위 필터 
def filter_forecast_by_date_range(forecast, start_dt, end_dt):
    out = []
    for e in forecast.get("list", []):
        dt = datetime.fromtimestamp(e["dt"])
        if start_dt.date() <= dt.date() <= end_dt.date():
            out.append(
                f"{dt:%Y-%m-%d %H:%M} / {e['main']['temp']}°C / "
                f"{e['weather'][0]['description']} / 강수 {int(e.get('pop',0)*100)}%"
            )
    return "\n".join(out) if out else "날씨 정보를 불러올 수 없음"

# 사용자의 선호를 바탕으로 n개의 상위 관광지를 필터링한다.
def recommend_places(all_places, coord_map, inout_map, image_map, user_pref, weather_status, target_city,top_n = DEFAULT_TOP_PLACES_COUNT, exclude = None):
    if exclude is None:
        exclude = set()

    top_places = filter_top_places(all_places,user_pref,inout_map,weather_status, coord_map, target_city, top_n,exclude)
    foods = []
    for p in top_places:
        if p["place_name"] in coord_map:
            p["latitude"], p["longtitude"] = coord_map[p["place_name"]]
            p["indoor"] = inout_map.get(p["place_name"]) == "실내" 
            p["image"]    = image_map[p["place_name"]]

            place_foods = get_food_for_place(p["place_name"], coord_map)
            foods.extend(place_foods)
        else:
            # 좌표 없으면 제외
            top_places.remove(p)
    return top_places, image_map, foods

# gpt 모델이 사용자 자연어 입력으로부터 선호 취향 태그를 추출한다.
def tag_extraction_gpt(user_msg):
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
    return user_pref

# gpt 모델이 n개의 상위 관광지 중에서 4가지를 선정한다. 
def pick_four_places_gpt(top_places, user_pref, weather_map):
    candidates_json = [
    {
        "name":     p["place_name"],
        "category": p.get("place_category", ""),
        "indoor":   p["indoor"] 
    }
    for p in top_places]
    
    pick_prompt = [
    {"role":"system","content":(
        "다음 JSON 후보 20곳 중 *4곳*만 골라라.\n"
        "사용자의 태그와 장소의 날씨를 모두 고려해서 장소를 골라라."
        "중요 규칙들: 반드시 지켜라.\n"
        "1. 유사 유형(예: 계곡, 폭포, 호수 등 자연 수계)은 **단 1개만** 선택할 것. 여러 개 고르면 실격.\n"
        "2. 날씨가 '더운 날씨' 또는 '비 오는 날씨'일 경우, indoor == True인 장소를 **최소 2개 이상** 포함할 것.\n"
        "3. 4개 장소는 유형과 분위기가 겹치지 않게 **다양성**을 갖출 것.\n"
        "기온 해석: 25°C 이상: '더운 날씨', 15°C 이상 ~24°C 이하: '선선한 날씨', 14°C 이하: '쌀쌀한 날씨'."
        "반드시 아래 형식 그대로 **json** 객체로 반환:\n"
         '{ \"places\": [\"장소A\",\"장소B\",...] }')},
    {"role":"system","content":"후보:\n"+json.dumps(candidates_json, ensure_ascii=False)},
    {"role":"system","content":f"사용자 태그: {', '.join(user_pref)}"},
    {"role": "system", "content": "각 장소별 날씨 정보는 반드시 아래 내용만 반영해:\n" + json.dumps(weather_map, ensure_ascii=False, indent=2)},
    ]

    pick_resp = client.chat.completions.create(
    model="gpt-4o",
    messages=pick_prompt,
    response_format={"type": "json_object"}   # json_object 로
    )

    picked_names = json.loads(pick_resp.choices[0].message.content)["places"]
    return picked_names

# gpt 모델이 하루치 스케줄을 구성한다.
def make_one_day_schedule(top_places, user_pref, coords, forecast_raw, food_dict, image_map, place_weather_map, date_str):
    # GPT 1차 관광지 선정: 4곳 고르기 
    picked_names = pick_four_places_gpt(top_places, user_pref, place_weather_map)

    # for debug
    print("🟡 GPT-pick:", picked_names)   

    # 방문 순서 최적화
    best_route = find_best_routes(picked_names, {n:coords[n] for n in picked_names}, len(picked_names))[0]
    ordered    = best_route["best_order"]
    
    weather_map = make_weather_map(forecast_raw, ordered ,date_str)
    print(weather_map)
    # 식당 
    lunch_place_name = ordered[1]   # 점심은 두 번째 장소로
    dinner_place_name = ordered[-1]  # 저녁은 마지막 장소로
    lunch_foods = food_dict[lunch_place_name]
    dinner_foods = food_dict[dinner_place_name]

    if lunch_foods:                       # 리스트가 비어 있지 않으면
        lunch_food = random.choice(lunch_foods)   # 랜덤으로 1곳 선택
    else:
        lunch_food = {"name": "없음", "url": "없음"}

    if dinner_foods:
        dinner_food = random.choice(dinner_foods)
    else:
        dinner_food = {"name": "없음", "url": "없음"}

    #for debug
    print("🟢 ordered:", ordered)

    # GPT 2차: 일정 설명
    system_msg = build_system_prompt(ordered, weather_map, user_pref, lunch_food, dinner_food)
    history = [{"role": "system", "content": system_msg}]
    history.append(
    {"role": "system",
     "content": "JSON 외 다른 텍스트를 절대 출력하지 마."}
    )


    # 모델 호출
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=history,
        response_format={"type": "json_object"}   # 순수 JSON 강제
    )

    schedule = json.loads(completion.choices[0].message.content)
    for sl in schedule.get("slots", []):
        sl["image"] = image_map.get(sl["place"],
                                "https://placehold.co/120x80?text=No+Image")
    
    # for debug
    print("🔵 slots:")
    for s in schedule["slots"]:
        print(f"   {s['label']} → {s['place']} ({s['time']})")

    #print(schedule)
    # ---------- 응답 ----------
    return {
        "date": date_str,
        "status":   "schedule_generated",
        "schedule": {
            "reason": "장소 순서: " + " → ".join(ordered),
            "slots":  schedule["slots"]
        },
        "picked":  picked_names,
        "ordered": ordered
    }

# 관광지 주변 식당 얻기 // 캐싱
def get_food_for_place(place_name, coord_map):
    if place_name in food_cache:
        return food_cache[place_name]

    lat, lon = coord_map.get(place_name, (None, None))
    if lat is None:
        food_cache[place_name] = []
        return []

    foods = select_food(lat, lon, place_name)
    food_cache[place_name] = foods or []
    return food_cache[place_name]

# 데일리 관광지 후보 가져오기
def pop_daily_candidates(pool, visited, k=10):
    remaining = [p for p in pool if p["place_name"] not in visited]
    return remaining[:k]

@csrf_exempt
def extract_tags(request):
    if request.method != "POST":
        return JsonResponse({"error": "허용되지 않은 메서드입니다."}, status=405)

    try:
        payload = json.loads(request.body.decode("utf-8"))
        user_msg = payload.get("message", "")
    except json.JSONDecodeError:
        return JsonResponse({"error": "잘못된 요청입니다."}, status=400)

    # tag_extraction_gpt가 StreamingHttpResponse를 반환할 수도 있으니 처리
    result = tag_extraction_gpt(user_msg)
    if isinstance(result, StreamingHttpResponse):
        return result

    # 리스트 형태의 태그를 JSON으로 반환
    return JsonResponse({"tags": result})

@csrf_exempt
def index(request):
    if request.method != "POST":
        return render(request, "main/chatting_boxes.html")

    data           = json.loads(request.body)
    user_msg       = data.get("message", "")
    target_city    = data.get("city", "광주")
    start_date_str = data.get("start_date")
    end_date_str   = data.get("end_date")
    user_pref      = data.get("user_pref", [])
    
    if not (start_date_str and end_date_str):
        return stream_response("여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.")

    # 태그 확정 단계 
    if not user_pref: # 아직 태그가 없으면 -> 추출 모드
        if not user_msg.strip():
            return stream_response("추천을 위해 선호하는 여행 스타일을 알려주세요! 원하는 분위기를 입력하면, 인공지능이 자동으로 선호 태그를 추출합니다!")
            
        # GPT 태그 프롬프트
        tag_result = tag_extraction_gpt(user_msg)
        if isinstance(tag_result, StreamingHttpResponse):
            return tag_result
        user_pref = tag_result

    # for debug
    print(user_pref)

    # 날짜, 날씨 
    start_dt, end_dt = map(lambda s: datetime.strptime(s, "%Y-%m-%d"),(start_date_str, end_date_str))
    diff_days = (end_dt - start_dt).days

    
    # 기본 이미지 플레이스홀더
    PLACEHOLDER = "https://placehold.co/120x80?text=No+Image"
    image_map = {p["place_name"]: p.get("image_path", PLACEHOLDER) for p in ALL_PLACES_CACHE}

    names      = [p["place_name"] for p in ALL_PLACES_CACHE]
    qs         = tour_db.objects.filter(place_name__in=names)
    inout_map = {q.place_name: q.InOut for q in qs} # 실내/실외 여부 매핑
    coord_map  = {q.place_name: (q.latitude, q.longtitude) for q in qs}

    # 위경도 가져오기기
    lat, lon = CITY_COORDS.get(target_city, (None, None))
    # OpenWeatherMap 5일 예보 API 호출 (매일 동일 forecast_raw 사용)
    forecast_raw = get_weather_forecast(lat, lon)


    def gen(image_map=image_map):
        visited_places = set()
        for day_idx in range(diff_days):
            date_i     = start_dt + timedelta(days=day_idx)
            date_str_i = date_i.strftime("%Y-%m-%d")

            # 오늘 날씨 정보
            daily_weather_status = get_simple_weather(forecast_raw, date_str_i)
            print("🔵 오늘의 날씨 대체로 ",daily_weather_status)
            today_places, image_map, foods_today = recommend_places(
            ALL_PLACES_CACHE, coord_map, inout_map, image_map,
            user_pref, daily_weather_status, target_city,
            top_n=DEFAULT_TOP_PLACES_COUNT,
            exclude=visited_places
            )
            food_dict_today = defaultdict(list)
            for food in foods_today:
                food_dict_today[food["standard"]].append(food)

            # 좌표 맵  
            coords_today = {p["place_name"]: (p["latitude"], p["longtitude"]) for p in today_places}

            # 날씨 맵  
            place_weather_map = get_place_weather_map(today_places, forecast_raw, date_str_i)

            # 1일 스케줄 생성 
            one_day = make_one_day_schedule(
                today_places, user_pref, coords_today,
                forecast_raw, food_dict_today, image_map,
                place_weather_map, date_str_i
            )
            visited_places.update(one_day["picked"])
            yield json.dumps(one_day, ensure_ascii=False) + "\n"

    return StreamingHttpResponse(
    gen(),
    content_type="application/x-ndjson; charset=utf-8"
    )


    """
    # 방문 이력 집합
    visited_places = set()

    # 다일정 결과 리스트
    all_day_schedules = []

    for day_idx in range(diff_days):

        print(f"\n🟪 {day_idx + 1}일차 일정 : \n")
        date_i     = start_dt + timedelta(days=day_idx)
        date_str_i = date_i.strftime("%Y-%m-%d")

        # 오늘 날씨 정보
        daily_weather_status = get_simple_weather(forecast_raw, date_str_i)
        print("🔵 오늘의 날씨 대체로 ",daily_weather_status)
        today_places, image_map, foods_today = recommend_places(
        ALL_PLACES_CACHE, coord_map, inout_map, image_map,
        user_pref, daily_weather_status, target_city,
        top_n=DEFAULT_TOP_PLACES_COUNT,
        exclude=visited_places
        )
        food_dict_today = defaultdict(list)
        for food in foods_today:
            food_dict_today[food["standard"]].append(food)

        # 좌표 맵  
        coords_today = {p["place_name"]: (p["latitude"], p["longtitude"]) for p in today_places}

        # 날씨 맵  
        place_weather_map = get_place_weather_map(today_places, forecast_raw, date_str_i)

        # 1일 스케줄 생성 
        one_day = make_one_day_schedule(
            today_places, user_pref, coords_today,
            forecast_raw, food_dict_today, image_map,
            place_weather_map, date_str_i
        )

        # 방문 기록 & 결과 누적
        visited_places.update(one_day["picked"])
        all_day_schedules.append(one_day)

    jsonr = JsonResponse({
    "status": "multi_day_generated" if diff_days >= 2 else "schedule_generated",
    "schedules": all_day_schedules
    })

    #print(jsonr.content.decode("utf-8"))
    #return jsonr
    """
    
