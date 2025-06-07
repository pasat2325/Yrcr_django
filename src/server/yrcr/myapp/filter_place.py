# 점수 가중치 교정 필요
import random
from haversine import haversine 
from .city_coords    import CITY_COORDS

def score_place(place, user_pref, in_out_map, weather_status, coord_map, city_center):
    score = 0.0
    place_name = place["place_name"]
    in_out = in_out_map.get(place_name, "실외")
    category = place.get("place_category")
    themes = set(place.get("themes", []))
    prefs = set(user_pref)

    # 1) 실내/실외 선호 반영
    if in_out in prefs:
        score += 1.0
    else:
        score -= 0.5

    # 2) 강수 패널티
    if weather_status == "비" and in_out =="실외":
        score -= 2.5

    # 3) 폭염 패널티
    if weather_status == "더운 날씨" and in_out == "실외":
        score -= 2.0    # 필요에 따라 조정

    # 3) 장소 카테고리 선호 반영
    if category in prefs:
        score += 1.7
    else:
        score -= 1.0
    
    # 4) 테마 태그 선호 반영
    score += len(themes & prefs) * 1.2

    # 5) 도심 (중심지)과의 거리 
    loc = coord_map.get(place_name)
    if loc:
        dist_km = haversine(loc, city_center)
        # 20km 반경 기준: 0km -> +1.0, 15km→0, 그 이상 -> –1.0까지
        normalized = max(-1.0, (20 - dist_km) / 20)
        score += normalized
    
    score += random.uniform(-0.01, 0.01)
    
    return score

def filter_top_places(all_places, user_pref, in_out_map, weather_status, coord_map, target_city, top_n, exclude = None):
    if exclude is None:
        exclude = set()
    
    scored: list[tuple[float, dict]] = []

    for place in all_places:
        name = place["place_name"]
        if name in exclude:
            continue
        score = score_place(place, user_pref,in_out_map, weather_status,coord_map, CITY_COORDS[target_city])
        scored.append((score,place))

    # 점수 기준 정렬
    scored.sort(key=lambda x: x[0], reverse=True)

    for idx, (sc, place) in enumerate(scored[:top_n], 1):
        print(f"{idx}. {place['place_name']} – score: {sc}")

    result: list[dict] = []
    for sc, place in scored:
        if place["place_name"] in exclude:
            continue
        result.append(place)
        if len(result) >= top_n:
            break

    return result