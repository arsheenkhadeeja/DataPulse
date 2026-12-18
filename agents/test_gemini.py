
from google import genai
import os

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("Gemini API key not found.")

client = genai.Client(api_key=api_key)

try:
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Explain data quality monitoring in one sentence."
    )

    print("\nGEMINI CONNECTION SUCCESSFUL!")
    print(response.text)

finally:
    client.close()
