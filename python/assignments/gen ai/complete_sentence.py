"""Sentence completion using OpenRouter."""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)
MODEL_ID = "google/gemini-3.8-flash"

def complete_sentence(sentence: str) -> str:
    prompt = f"Complete the sentence naturally:\n{sentence}"
    response = client.chat.completions.create(
    model=MODEL_ID,
    messages=[{"role": "user", "content": prompt}],
    temperature=0.7,
    max_tokens=300
)
    return response.choices[0].message.content.strip()

if __name__ == "__main__":
    print(complete_sentence("Artificial Intelligence is "))
