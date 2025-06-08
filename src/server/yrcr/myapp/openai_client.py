# myapp/openai_client.py
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # .env에서 키 로드
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
