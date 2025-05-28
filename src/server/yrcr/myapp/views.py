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

        #target_city = data.get("city")
        #start_date_str = data.get("start_date")
        #end_date_str = data.get("end_date")
        target_city = data.get("city", "광주")
        start_date_str = data.get("start_date", "2025-05-23")
        end_date_str = data.get("end_date", "2025-05-24")

        target_start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        target_end_date = datetime.strptime(end_date_str, "%Y-%m-%d")


        # 관광지역 위경도 기준 관광일자의 날씨 정보 가져오기(현 기준 최대 5일치 forecast)
        # 사용자 정보 입력 -> 관광지역 정보 추출, 관광일자 정보 추출 -> 위경도 변환 -> OpenWeatherMap API 호출
        lat, lon = CITY_COORDS.get(target_city)
        weather_summary = ""

        # 관광 일자 날씨가 예측 가능한 범위인가?
        if is_forecast_range_valid(target_start_date, target_end_date):
            weather = get_weather_forecast(lat, lon)
            filtered = filter_forecast_by_date_range(weather, target_start_date, target_end_date)
            weather_summary = "\n".join(
                [f"{w['date']} {w['time']} / {w['temp']}°C / {w['weather']} / 강수확률 {int(w['rain_prob']*100)}%"
                 for w in filtered])
            for w in filtered:
                print(f"🌤️ 날씨 정보: {w['date']} {w['time']} | {w['temp']}°C | {w['weather']} | 강수확률 {int(w['rain_prob']*100)}%")
        else:
            weather_summary = f"{start_date_str}~{end_date_str} 날씨는 예보 범위를 초과해서 제공 할 수 없음."

        print("날씨:", weather_summary)

        # GPT 메시지 구성
        if 'chat_history' not in request.session:
            request.session['chat_history'] = []

        history = request.session['chat_history']
        history.clear()

        history.append({
            "role": "system",
            "content": "너는 사용자의 여행 스타일을 파악해 현실적인 일정을 추천하는 친절한 여행 플래너야. "
                       "사용자가 선택한 지역과 날짜, 날씨 예보, 그리고 여행 취향을 참고해서 일정 추천을 구성해줘. "
                       "실외/실내 활동은 날씨에 따라 결정하고, 일정은 아침-점심-오후-저녁으로 나눠줘."
        })

        history.append({
            "role": "system",
            "content": f"여행 지역: {target_city}, 여행일자: {start_date_str}~{end_date_str}"
        })

        history.append({
            "role": "system",
            "content": f"해당 지역의 날씨 예보:\n{weather_summary}"
        })

        history.append({
            "role": "user",
            "content": user_msg
        })

        request.session['chat_history'] = history

        # GPT 응답 생성
        def generate():
            assistant_text = ""
            stream = client.chat.completions.create(
                model="gpt-4o",  # 배포할 땐 gpt-4o
                messages=history,
                stream=True,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    part = chunk.choices[0].delta.content
                    assistant_text += part
                    yield part

            history.append({
                "role": "assistant",
                "content": assistant_text
            })
            request.session['chat_history'] = history

        return StreamingHttpResponse(generate(), content_type="text/plain")

    return render(request, 'main/chatting_boxes.html')
