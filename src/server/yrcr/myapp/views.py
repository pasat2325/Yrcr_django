import json
from django.shortcuts import render
from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .utils.http_helper         import stream_response
from .scheduling.tag_extraction import tag_extraction_gpt
from .services.plan_service import generate_schedule_stream

@csrf_exempt
def extract_tags(request):
    if request.method != "POST":
        return JsonResponse({"error": "허용되지 않은 메서드입니다."}, status=405)

    try:
        payload = json.loads(request.body.decode("utf-8"))
        user_msg = payload.get("message", "")
    except json.JSONDecodeError:
        return JsonResponse({"error": "잘못된 요청입니다."}, status=400)

    # tag_extraction_gpt가 StreamingHttpResponse를 반환할 수도 있으니 처리
    result = tag_extraction_gpt(user_msg)
    if isinstance(result, StreamingHttpResponse):
        return result

    # 리스트 형태의 태그를 JSON으로 반환
    return JsonResponse({"tags": result})

@csrf_exempt
def index(request):
    if request.method != "POST":
        return render(request, "main/chatting_boxes.html")

    data           = json.loads(request.body)
    user_msg       = data.get("message", "")
    target_city    = data.get("city", "광주")
    start_date_str = data.get("start_date")
    end_date_str   = data.get("end_date")
    user_pref      = data.get("user_pref", [])
    
    if not (start_date_str and end_date_str):
        return stream_response("여행 일정을 도와드릴게요 😊\n먼저 여행 날짜를 선택해 주세요.")

    # 태그 확정 단계 
    if not user_pref: # 아직 태그가 없으면 -> 추출 모드
        if not user_msg.strip():
            return stream_response("추천을 위해 선호하는 여행 스타일을 알려주세요! 원하는 분위기를 입력하면, 인공지능이 자동으로 선호 태그를 추출합니다!")

        tag_result = tag_extraction_gpt(user_msg)
        if isinstance(tag_result, StreamingHttpResponse):
            return tag_result
        user_pref = tag_result

    # 스케줄 스트림 호출
    stream = generate_schedule_stream(data)
    return StreamingHttpResponse(
        stream,
        content_type="application/x-ndjson; charset=utf-8"
    )


   