import requests
import os

def select_food(latitude, longtitude,s_place_name):
    api_key = os.getenv("KAKAO_API_KEY")
    url = "https://dapi.kakao.com/v2/local/search/category.json"
    headers = {
        "Authorization": api_key
    }
    params = {
        "category_group_code": "FD6",
        "y": latitude,
        "x": longtitude,
        "radius": 10000,
        "sort": "distance",
        "size": 5
    }
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    data = resp.json()  # 원본 JSON

    food = []
    for doc in data.get("documents", []):
        food.append({
            "name":     doc.get("place_name"),
            "url":      doc.get("place_url"),
            "standard": s_place_name
        })

    return food