# 점수 가중치 교정 필요
def score_place(place, user_pref, in_out_map):
    score = 0

    # 실내/실외
    in_out = in_out_map.get(place["place_name"])
    if "실내" in user_pref and in_out == "실내":
        score += 1
    if "실외" in user_pref and in_out == "실외":
        score += 1

    # 장소 카테고리 선호 반영
    if place.get("place_category") in user_pref:
        score += 1
    
    # 감성 및 경험 카테고리 선호 반영
    for tag in user_pref:
        if tag in place.get("themes", []):
            score += 1
    
    return score

def filter_top_places(all_places, user_pref, in_out_map, top_n, exclude):
    if exclude is None:
        exclude = set()
    
    scored = []

    for place in all_places:
        name = place["place_name"]
        if name in exclude:
            continue
        score = score_place(place, user_pref,in_out_map)
        scored.append((name,score))

    scored.sort(key = lambda x: x[1], reverse= True)
    top_names = [name for name, _ in scored[:top_n]]
    return [p for p in all_places if p["place_name"] in top_names]