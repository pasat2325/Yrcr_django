import json
from ..openai_client import client

# gpt 모델이 n개의 상위 관광지 중에서 4가지를 선정한다. 
def pick_four_places_gpt(top_places, user_pref, slot_weather):
    candidates = [
    {
        "name":     p["place_name"],
        "category": p.get("place_category", ""),
        "indoor":   p["indoor"] 
    }
    for p in top_places]

    pick_prompt = [
    {"role":"system","content":(
        "아래 후보(candidates)중에서 '아침', '점심','오후','저녁' 각각 한 곳을 골라라.\n"
        "각 슬롯마다 slot, name, reason을 반환하고, 반드시 JSON 형식으로만 응답하라:\n\n"
        "reason은 1~2 문장으로 선정 이유를 친절한 말투로 반환해야 한다."
        "중요 규칙들: 반드시 지켜라.\n"
        "1. 유사 유형(예: 계곡, 폭포, 호수)은 **최대 1개만** 선택.\n"
        "2. 해당 슬롯(slot_weather)의 날씨를 고려해서 강수 30% 이상인 슬롯에는 indoor==True인 곳만.\n"
        "3. 4개 장소는 유형과 분위기가 겹치지 않게 **다양성**을 갖출 것.\n"
        "4. 사용자 태그(user_tag) 도 함께 반영할 것."
        "기온 해석: 25°C 이상: '더운 날씨', 15°C 이상 ~24°C 이하: '선선한 날씨', 14°C 이하: '쌀쌀한 날씨'."
        "반드시 아래 형식 그대로 **json** 객체로 반환:\n"
        "{\n"
            "  \"schedule\":[\n"
            "    {\"slot\":\"아침\",\"name\":\"장소A\",\"reason\":\"이유...\"},\n"
            "    {\"slot\":\"점심\",\"name\":\"장소B\",\"reason\":\"이유...\"},\n"
            "    {\"slot\":\"오후\",\"name\":\"장소C\",\"reason\":\"이유...\"},\n"
            "    {\"slot\":\"저녁\",\"name\":\"장소D\",\"reason\":\"이유...\"}\n"
            "  ]\n"
        "}\n\n"

        )},
        {"role":"system","content": json.dumps({
            "candidates":    candidates,
            "slot_weather":  slot_weather,
            "user_tags":     user_pref
        }, ensure_ascii=False)}
    ]

    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=pick_prompt,
        response_format={"type":"json_object"}
    )
    raw = resp.choices[0].message.content
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError(f"GPT 응답이 JSON이 아닙니다: {raw!r}")

    return parsed["schedule"]
