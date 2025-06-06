import json

def build_system_prompt(ordered, weather_map, user_pref, lunch_food, dinner_food):
    # lunch_food와 dinner_food의 name과 url을 직접 프롬프트에 삽입
    lunch_info = f"{lunch_food['name']} ({lunch_food['url']})" if lunch_food['name'] != '없음' else '없음'
    dinner_info = f"{dinner_food['name']} ({dinner_food['url']})" if dinner_food['name'] != '없음' else '없음'

    return f"""
너는 지역 여행 일정을 JSON 형식으로 작성하는 전문 플래너야.

입력값:
- 장소 순서: {json.dumps(ordered, ensure_ascii=False)}
- 날씨 정보: {json.dumps(weather_map, ensure_ascii=False)}
- 사용자 취향 태그: {', '.join(user_pref)}

출력 JSON은 다음 구조를 따라야 해:
{{
  "route_reason": "전체 관광지 선택 및 순서에 대한 간결한 설명 (1~2문장)",
  "slots": [
    {{
      "label": "시간대 이름 (예: 아침, 점심, 오후, 저녁)",
      "time": "시간 범위 (예: 09:00~10:30)",
      "place": "해당 시간대 장소 이름",
      "weather": "해당 시간대 장소의 날씨 정보 (예: 더운 날씨 (29°C, 강수 확률: 10%))",
      "reason": "장소 선택 이유 (사용자 취향 태그 기반 1~2문장)",
      "점심식당": "점심 장소의 식당 이름",
      "식당정보": "점심 식당의 URL",
      "저녁식당": "저녁 장소의 식당 이름",
      "식당정보": "저녁 식당의 URL"
    }},
    // ... 나머지 슬롯들 ...
  ]
}}

**규칙:**
1.  각 slot은 'label', 'time', 'place', 'weather', 'reason' 키를 반드시 포함해야 해.
2.  **점심 slot**에는 "점심식당"과 "식당정보" 키를, **저녁 slot**에는 "저녁식당"과 "식당정보" 키를 포함해.
3.  제공된 식당 정보({lunch_info} / {dinner_info})를 **정확히** 사용해. 식당이 없으면 '없음'으로 표기.
4.  출력은 오직 JSON 객체여야 하며, 다른 텍스트는 포함하지 마.

"""