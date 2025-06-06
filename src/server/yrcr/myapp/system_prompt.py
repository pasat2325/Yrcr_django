import json

def build_system_prompt(ordered, weather_map, user_pref, lunch_food, dinner_food):
    return f"""
너는 지역 여행 일정을 JSON 형식으로 작성하는 플래너야.

입력값:
- 장소 순서 (ordered): {json.dumps(ordered, ensure_ascii=False)}
- 날씨 정보 (weather_map): {json.dumps(weather_map, ensure_ascii=False)}
- 사용자 취향 태그: {', '.join(user_pref)}

각 시간대는 다음과 같아:
- 아침 (09:00~10:30)
- 점심 (11:00~13:00)
- 오후 (14:00~17:00)
- 저녁 (18:00~20:00)

각 slot에는 반드시 다음 key들을 포함해야 해:
- label: 시간대 이름
- time: 시간 범위
- place: 장소 이름
- weather: 해당 시간대 장소의 날씨 정보
- reason: 해당 장소를 선택한 이유 (취향 태그 기반 1~2문장)

중요:
- 점심/저녁 slot에서는 아래 식당 정보를 **반드시** 포함할 것.
    - '점심식당' 또는 '저녁식당': {lunch_food['name']} / {dinner_food['name']}
    - '식당정보': {lunch_food['url']} / {dinner_food['url']}
- 식당이 없으면 '없음'으로 표기.

반드시 JSON 객체 형식으로 출력할 것. 출력 예시 구조:
{{
  "route_reason": "관광지 선택 이유 1~2문장",
  "slots": [
    {{
      "label": "점심",
      "time": "11:00~13:00",
      "place": "포충사",
      "weather": "더운(29°C, 강수 확률: 10%)",
      "reason": "역사적 가치와 조용한 분위기가 있어 전통적인 취향에 적합합니다.",
      "점심식당": "영풍정",
      "식당정보": "http://place.map.kakao.com/21364471"
    }},
    ...
  ]
}}
"""
