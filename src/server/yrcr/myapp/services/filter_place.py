# 점수 가중치 교정 필요
import random
from haversine import haversine 
from ..data.city_coords    import CITY_COORDS

def score_place(place, user_pref, in_out_map, weather_status, coord_map, city_center):
    base_score = 50.0
    place_name = place["place_name"]
    in_out = in_out_map.get(place_name, "실외")
    category = place.get("place_category")
    themes = set(place.get("themes", []))
    prefs = set(user_pref)

    # 1) 긍정 요소
    if in_out in prefs:
        base_score += 10
    if category in prefs:
        base_score += 15
    base_score += len(themes & prefs) * 8

    # 날씨 패널티 (곱셈으로 처리)
    weather_penalty = 1.0
    if weather_status == "비" and in_out == "실외":
        weather_penalty = 0.6
    if weather_status == "더운 날씨" and in_out == "실외":
        weather_penalty = 0.7

    # 도심 (중심지)과의 거리 
    loc = coord_map.get(place_name)
    if loc:
        dist_km = haversine(loc, city_center)
        # 20km 반경 기준: 0km -> +1.0, 15km ->0, 그 이상 -> –1.0까지
        normalized = max(-6.0, (20 - dist_km) / 20 * 6)
        base_score += normalized
    
    base_score += random.uniform(-0.01, 0.01)

    final_score = base_score * weather_penalty
    
    return final_score

def filter_top_places(all_places, user_pref, in_out_map, weather_status, coord_map, target_city, top_n, exclude=None):
    if exclude is None:
        exclude = set()
    
    candidates = [p for p in all_places if p["place_name"] not in exclude]
    
    scored = [(score_place(place, user_pref, in_out_map, weather_status, coord_map, CITY_COORDS[target_city]), place) 
              for place in candidates]
    
    scored.sort(key=lambda x: x[0], reverse=True)
    
    print("\n📊 관광지 점수:")
    for score, place in scored[:top_n]:
        print(f"- {place['place_name']}: {score:.2f}")

    # 상위 top_n개 리턴
    return [place for score, place in scored[:top_n]]