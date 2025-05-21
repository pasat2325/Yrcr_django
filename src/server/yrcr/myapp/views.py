from django.shortcuts import render
from django.http import StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv
import google.generativeai as genai
import json
import os

load_dotenv()
api_key=os.getenv('GOOGLE_API_KEY')
genai.configure(api_key=api_key)

model = genai.GenerativeModel('gemini-1.5-flash')

# gemini 버전 확인
# for m in genai.list_models():
#   if 'generateContent' in m.supported_generation_methods:
#     print(m.name)

def stream_gemini_response(prompt):
    chat = model.start_chat()
    response_stream = chat.send_message(prompt, stream=True)

    for chunk in response_stream:
        parts = chunk.candidates[0].content.parts
        for part in parts:
            if hasattr(part, "text"):
                yield part.text


@csrf_exempt
def index(request):
    if request.method =='POST':
        data = json.loads(request.body)
        prompt = data.get("message")
        return StreamingHttpResponse(stream_gemini_response(prompt), content_type="text/plain")
    return render(request, 'main/chatting_boxes.html')

