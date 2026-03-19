import google.generativeai as genai
import os
from app.config import GEMINI_API_KEY
genai.configure(api_key=os.getenv(GEMINI_API_KEY))

try:
    model = genai.GenerativeModel("gemini-2.5-flash")

    response = model.generate_content("Say OK if API is working")

    print("✅ SUCCESS:")
    print(response.text)

except Exception as e:
    print("❌ ERROR:")
    print(e)