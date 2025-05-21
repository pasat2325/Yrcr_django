import requests
import json
import os
from dotenv import load_dotenv

def get_weather_condition(lat, lon):
    api_key=os.getenv("OPENWEATHERMAP_API_KEY")
    url = (
        f"https://api.openweathermap.org/data/2.5/weather?"
        f"lat={lat}&lon={lon}&appid={api_key}&units=metric&lang=en"
    )

    result = requests.get(url)
    data = result.json()
    
    return {
        "main": data["weather"][0]["main"],        # ex: Clear, Rain
        "description": data["weather"][0]["description"],
        "temperature": data["main"]["temp"]
    }