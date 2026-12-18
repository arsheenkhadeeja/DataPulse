
import os
from groq import Groq, APIStatusError

# Get API key from environment
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    print("ERROR: Groq API key not found.")
    print("Please enter your API key in the terminal first.")
    raise SystemExit(1)

client = Groq(api_key=api_key)

try:
    print("\nConnecting to Groq...")
    
    # Check available models
    models = client.models.list()
    available_models = [model.id for model in models.data]

    print("Groq API connection successful!")
    print("\nChecking available models...")

    model_name = "openai/gpt-oss-120b"

    if model_name not in available_models:
        print("\nRecommended model unavailable.")
        print("Available models:")
        
        for model in available_models:
            print("-", model)

        raise SystemExit(1)

    print(f"\nUsing model: {model_name}")

    # Send test request
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": "You are the DataPulse AI assistant."
            },
            {
                "role": "user",
                "content": (
                    "Explain data quality monitoring "
                    "in one sentence."
                )
            }
        ],
        temperature=0.2,
        max_completion_tokens=300
    )

    print("\n" + "=" * 45)
    print("DATAPULSE AI CONNECTION SUCCESSFUL!")
    print("=" * 45)

    print("\nGemini/Groq test response:")
    print(response.choices[0].message.content)

    print("\nOur AI connection is ready!")

except APIStatusError as error:
    print("\nAPI REQUEST FAILED")
    print("Status code:", error.status_code)
    print("Details:", error.body)

except Exception as error:
    print("\nCONNECTION FAILED")
    print("Error type:", type(error).__name__)
    print("Details:", str(error))

finally:
    client.close()
