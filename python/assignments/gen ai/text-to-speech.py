"""Generate speech audio using OpenRouter's text-to-speech endpoint."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL_ID = "google/gemini-3.8-flash-tts"

def text_to_speech(text: str, output_file: str = "output.mp3") -> None:
    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is missing. Add it to your .env file.")

    response = requests.post(
        "https://openrouter.ai/api/v1/audio/speech",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL_ID,
            "input": text,
            "voice": "Zephyr",
            "response_format": "mp3",
        },
        timeout=120
    )
    response.raise_for_status()
    with open(output_file, "wb") as audio_file:
        audio_file.write(response.content)
    print(f"Audio saved to {output_file}")

if __name__ == "__main__":
    text_to_speech("Hello! This is speech generated using OpenRouter.")
