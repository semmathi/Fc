"""
Zero-shot prompting using OpenRouter.
No examples are provided; the model performs the requested classification directly.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
MODEL_ID = "google/gemini-3.8-flash"

def classify_sentiment(review: str) -> str:
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )
    prompt = (
        "Classify the sentiment of this customer review as Positive, Negative, "
        "or Neutral. Respond with only one word.\n\n"
        f"Review: {review}"
    )
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300
    )
    return response.choices[0].message.content.strip()

if __name__ == "__main__":
    sample_reviews = [
        "The battery life is incredible and the screen is super sharp!",
        "Arrived two days late and the packaging was damaged.",
        "It does the job, nothing particularly special about it.",
    ]
    for review in sample_reviews:
        print(f"Review: {review}")
        print(f"Sentiment: {classify_sentiment(review)}\n")
