from django.shortcuts import render
from django.http import StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv
from openai import OpenAI
import json
import os

# .env 로드 및 API 키 설정
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

@csrf_exempt
def index(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        user_msg = data.get("message")

        # 세션에 대화 히스토리 없으면 초기화
        if 'chat_history' not in request.session:
            request.session['chat_history'] = [
                {
                    "role": "system",
                    "content": "너는 사용자의 여행 스타일을 파악해 맞춤형 일정을 추천하는 친절한 여행 플래너야. "
                               "지역 축제, 전시, 날씨 등도 반영해서 현실적인 제안을 해줘."
                }
            ]

        # 사용자 메시지 저장
        request.session['chat_history'].append({
            "role": "user",
            "content": user_msg
        })

        # GPT 스트리밍 응답 생성
        def generate():
            assistant_text = ""
            stream = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=request.session['chat_history'],
                stream=True,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    part = chunk.choices[0].delta.content
                    assistant_text += part
                    yield part

            # 응답을 히스토리에 저장
            request.session['chat_history'].append({
                "role": "assistant",
                "content": assistant_text
            })
            request.session.modified = True  # 세션 변경 알림

        return StreamingHttpResponse(generate(), content_type="text/plain")

    # GET 요청 시 템플릿 렌더링
    return render(request, 'main/chatting_boxes_new.html')
