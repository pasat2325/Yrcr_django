from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import random

@csrf_exempt
def index(request):
    if request.method =='POST':
        number = random.randint(0,10)
        return JsonResponse({
            "random_number": number
        })
    return render(request,"main/chatting_boxes.html")