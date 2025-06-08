import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict

from ..models import tour_db
from ..data.city_coords import CITY_COORDS
from .weather_service import get_weather_forecast, get_simple_weather, get_slot_weather
from .filter_place     import filter_top_places
from .food_service     import select_food
from ..scheduling.build_schedule import build_schedule_from_picked
from ..scheduling.pick_places    import pick_four_places_gpt


# 관광지 추천 시 기본으로 선택할 상위 장소의 개수
DEFAULT_TOP_PLACES_COUNT = 10

# tour.json 캐싱
BASE_DIR  = Path(__file__).resolve().parent.parent
JSON_PATH = BASE_DIR / "data" / "tour.json"
with open(JSON_PATH, encoding="utf-8") as f:
    ALL_PLACES = json.load(f)

# 식당 캐시
_food_cache: dict[str, list[dict]] = {}


def get_food_for_place(place_name, coord_map):
    if place_name in _food_cache:
        return _food_cache[place_name]

    lat, lon = coord_map.get(place_name, (None, None))
    if lat is None:
        _food_cache[place_name] = []
        return []

    foods = select_food(lat, lon, place_name)
    _food_cache[place_name] = foods or []
    return _food_cache[place_name]

# 사용자의 선호를 바탕으로 n개의 상위 관광지를 필터링한다.
def recommend_places(all_places, coord_map, inout_map, image_map, user_pref, weather_status, target_city,top_n, exclude = None):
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

def generate_schedule_stream(payload: dict):
    
    # 1. 파라미터
    start_date = payload["start_date"]
    end_date   = payload["end_date"]
    user_pref  = payload.get("user_pref", [])
    city       = payload.get("city", "광주")
    
    # 2. 날짜 및 차수
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt   = datetime.strptime(end_date,   "%Y-%m-%d")
    days_count = (end_dt - start_dt).days

    # 3) DB에서 관광지의 좌표, 실내외 정보 로드
    names = [p["place_name"] for p in ALL_PLACES]
    qs    = tour_db.objects.filter(place_name__in=names)
    inout_map = {q.place_name: q.InOut for q in qs}
    coord_map = {q.place_name: (q.latitude, q.longtitude) for q in qs}

    # 4) 도시별 예보 가져오기 (도심 좌표 기준)
    lat, lon    = CITY_COORDS.get(city, (None,None))
    forecast_raw = get_weather_forecast(lat, lon)

    # 5) 관광지별 이미지 맵
    PLACEHOLDER = "https://placehold.co/120x80?text=No+Image"
    image_map = {p["place_name"]: p.get("image_path", PLACEHOLDER) for p in ALL_PLACES}

    def _gen(image_map = image_map):
        visited_places = set()

        for day_idx in range(days_count):
            date_i     = start_dt + timedelta(days=day_idx)
            date_str_i = date_i.strftime("%Y-%m-%d")

            # 날씨
            daily_weather_status = get_simple_weather(forecast_raw, date_str_i)
            slot_weather = get_slot_weather(forecast_raw,date_str_i)

            # for debug
            print("🔵 오늘의 날씨는 대체로 ",daily_weather_status)
            print("🔵 슬롯 날씨 ",slot_weather)

            top_places, image_map, foods = recommend_places(
                ALL_PLACES, coord_map, inout_map, image_map,
                user_pref, daily_weather_status, city,
                top_n=DEFAULT_TOP_PLACES_COUNT,
                exclude=visited_places
            )

            food_dict = defaultdict(list)
            for f in foods:
                food_dict[f["standard"]].append(f)
            
            # 하루 일정 생성성
            picks = pick_four_places_gpt(top_places, user_pref, slot_weather)
            one_day = build_schedule_from_picked(
                picks, slot_weather, food_dict,
                {p["place_name"]: p.get("image_path","") for p in ALL_PLACES},
                date_str_i
            )
            print("🟡 GPT-pick:", picks) 


            # 방문 추적
            for slot in one_day["slots"]:
                visited_places.add(slot["place"])

            yield json.dumps(one_day, ensure_ascii=False) + "\n"
    
    return _gen()




