import os
from groq import Groq
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

def test_groq():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        print("❌ Groq API Key is not set or is the default placeholder.")
        return False
        
    try:
        client = Groq(api_key=api_key)
        models = client.models.list()
        print("✅ Groq API connection successful. Available models:", len(models.data))
        return True
    except Exception as e:
        print("❌ Groq API connection failed:", e)
        return False

def test_openai():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("❌ OpenAI API Key is not set or is the default placeholder.")
        return False
        
    try:
        client = OpenAI(api_key=api_key)
        # Simple test to verify the key works
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Hello! Are you working?"}],
            max_tokens=10
        )
        print("✅ OpenAI API connection successful. Response:", response.choices[0].message.content.strip())
        return True
    except Exception as e:
        print("❌ OpenAI API connection failed:", e)
        return False

if __name__ == "__main__":
    print("Testing API Connections...\n")
    test_groq()
    print("-" * 30)
    test_openai()
    print("\nTest complete.")
