import requests
import os



def get_weather_forecast(lat, lon):
    api_key=os.getenv("OPENWEATHERMAP_API_KEY")
    url = (
        f"https://api.openweathermap.org/data/2.5/forecast?"
        f"lat={lat}&lon={lon}&appid={api_key}&units=metric&lang=en"
    )

    response = requests.get(url)
    return response.json()
