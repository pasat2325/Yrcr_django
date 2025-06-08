import json
from ..utils.http_helper import stream_response
from ..openai_client import client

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