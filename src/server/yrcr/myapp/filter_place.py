# 사용자의 선호 태그(장소 태그 + 감성 태그)
"""
[
  "감성",
  "조용한",
  "활기찬",
  "인스타감성",
  "전통적인",
  "현대적인",
  "힐링",
  "실내",
  "실외", 
  "혼자가기좋은",
  "데이트코스",
  "가족과함께",

  "실내/외",
  "오락", 
  "레저/스포츠", 
  "자연관광", 
  "문화시설", 
  "역사/유적지", 
  "음식"
]  


all_places = [
    {
        "id": "P001",
        "name": "광주호수생태공원",
        "실내/외": "실외",
        "카테고리": "자연관광",
        "태그": ["감성", "힐링", "혼자가기좋은"]
    },
    {
        "id": "P002",
        "name": "광주미술관",
        "실내/외": "실내",
        "카테고리": "문화시설",
        "태그": ["감성", "조용한", "데이트코스"]
    },
    ...
]

"""
def score_place(place, user_pref):
    score = 0

    # 실내/실외
    in_out = place.get("실내/외")
    if "실내" in user_pref and in_out == "실내":
        score += 1
    if "실외" in user_pref and in_out == "실외":
        score += 1

    # 장소 카테고리 선호 반영
    if place.get("카테고리") in user_pref:
        score += 1
    
    # 감성 및 경험 카테고리 선호 반영
    for tag in user_pref:
        if tag in place.get("태그", []):
            score += 1
    
    return score

def filter_top_places(all_places, user_pref, top_n = 20):
    for place in all_places:
        place["score"] = score_place(place,user_pref)
    return sorted(all_places, key=lambda p: p["score"], reverse=True)[:top_n]
