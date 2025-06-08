from datetime import time
import random

# 일정 슬롯 고정 시간
SLOTS = [
    ("아침", time(9,0), time(10,30)),
    ("점심", time(12,0), time(13,30)),
    ("오후", time(15,0), time(16,30)),
    ("저녁", time(18,0), time(19,30)),
]

def build_schedule_from_picked(picked_places, slot_weather, food_dict, image_map, date_str):
    """
    picked_places : [
        {"slot":"아침","name":"장소A","reason":"..."},
        … (4개)
    ]
    slot_weather  : {"아침":"맑음,22°C,강수0%", …}
    food_dict     : {place_name: [food_items], …}
    image_map     : {place_name: image_url, …}
    date_str      : "YYYY-MM-DD"
    """
    # 슬롯 이름 to 시간 매핑
    slot_times = {label: (start, end) for label, start, end in SLOTS}

    slots = []
    for pick in picked_places:
        label  = pick["slot"]
        place  = pick["name"]
        reason = pick["reason"]
        start_t, end_t = slot_times[label]

        # 점심/저녁 식당 고르기
        lunch  = {}
        dinner = {}
        if label == "점심":
            lunch  = random.choice(food_dict.get(place, [])) or {"name":"없음","url":""}
        if label == "저녁":
            dinner = random.choice(food_dict.get(place, [])) or {"name":"없음","url":""}

        slots.append({
            "label":     label,
            "time":      f"{start_t.strftime('%H:%M')}~{end_t.strftime('%H:%M')}",
            "place":     place,
            "weather":   slot_weather.get(label, "정보없음"),
            "reason":    reason,
            "점심식당":    lunch.get("name",""),
            "점심식당정보":    lunch.get("url",""),
            "저녁식당":    dinner.get("name",""),
            "저녁식당정보":    dinner.get("url", ""),
            "image":     image_map.get(place, "")
        })

    return {
        "date":  date_str,
        "status":"schedule_generated",
        "slots": slots
    }
