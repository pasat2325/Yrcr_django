from django.shortcuts import render
from django.http import StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from .weather import get_weather_forecast
from datetime import datetime, timedelta
from .city_coords import CITY_COORDS
from dotenv import load_dotenv
from openai import OpenAI
import json
import os

# .env 로드 및 API 키 설정
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def filter_forecast_by_date_range(forecast_data, start_date, end_date):
    result = []
    for entry in forecast_data["list"]:
        dt = datetime.fromtimestamp(entry["dt"])
        if start_date.date() <= dt.date() <= end_date.date():
            result.append({
                "date": dt.strftime("%Y-%m-%d"),
                "time": dt.strftime("%H:%M"),
                "temp": entry["main"]["temp"],
                "weather": entry["weather"][0]["description"],
                "rain_prob": entry.get("pop", 0.0)
            })
    return result

def is_forecast_range_valid(start_date, end_date):
    today = datetime.now()
    max_forecast_date = today + timedelta(days=5)
    return end_date <= max_forecast_date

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

        history = request.session.get('chat_history', [])
        history.append({
            "role" : "user",
            "content" : user_msg
        })
        request.session['chat_history'] = history

        # 관광지역 위경도 기준 관광일자의 날씨 정보 가져오기(현 기준 최대 5일치 forecast)
        # 사용자 정보 입력 -> 관광지역 정보 추출, 관광일자 정보 추출 -> 위경도 변환 -> OpenWeatherMap API 호출
        target_city = "광주"
        target_start_date = datetime(2025,5,23) # 관광 시작 일자
        target_end_date = datetime(2025,5,24) # 관광 종료 일자
        lat, lon = CITY_COORDS.get(target_city)
        if not is_forecast_range_valid(target_start_date, target_end_date):
            fallback_msg = (
                f"{target_start_date.strftime('%Y-%m-%d')}부터 {target_end_date.strftime('%Y-%m-%d')}까지의 날씨 예보는 "
                "5일 예측 범위를 벗어나서 제공할 수 없어. 날씨 조건은 제외하고 일정을 구성해줘."
                )
            print("날씨 정보 조회 불가")
            history.insert(1, {
                "role": "system",
                "content": fallback_msg
                })
            request.session['chat_history'] = history
        else:
            weather_forecast_5days = get_weather_forecast(lat, lon)
            weather_schedule = filter_forecast_by_date_range(weather_forecast_5days, target_start_date, target_end_date)
            weather_summary = "\n".join(
                [f"{w['date']} {w['time']} / {w['temp']}°C / {w['weather']} / 강수확률 {int(w['rain_prob']*100)}%" for w in weather_schedule]
                )
            
            for w in weather_schedule:
                print(f"🌤️ 날씨 정보: {w['date']} {w['time']} | {w['temp']}°C | {w['weather']} | 강수확률 {int(w['rain_prob']*100)}%")
            
            history.insert(1, {
                "role": "system",
                "content": f"다음은 여행 예정일의 지역별 날씨 예보야:\n{weather_summary}\n이를 참고해서 실외/실내 활동을 구분해줘."
                })
            request.session['chat_history'] = history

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

            history = request.session.get('chat_history', [])
            history.append({
            "role": "assistant",
            "content": assistant_text
            })
            request.session['chat_history'] = history

        return StreamingHttpResponse(generate(), content_type="text/plain")

    # GET 요청 시 템플릿 렌더링
    return render(request, 'main/chatting_boxes_new.html')

