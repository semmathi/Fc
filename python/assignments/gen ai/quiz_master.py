"""LLM-powered word guessing game using OpenRouter."""
import os
import random
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)
MODEL_ID = "google/gemini-3.8-flash"
WORDS = ["python", "database", "algorithm", "network", "javascript"]

def generate_hint(word: str) -> str:
    prompt = f"Give a short hint without using the word itself: {word}"
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=300
    )
    return response.choices[0].message.content.strip()

def check_guess(word: str, guess: str) -> bool:
    prompt = f"""Target word: {word}
User guess: {guess}

Is the guess correct or close in meaning?
Reply only YES or NO."""
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    answer = response.choices[0].message.content.strip().upper()
    return answer.startswith("YES")

def play_game():
    word = random.choice(WORDS)
    attempts = 3
    print("\n=== Word Guessing Game (OpenRouter Powered) ===")
    print(f"Hint: {generate_hint(word)}")

    while attempts > 0:
        guess = input("\nEnter your guess: ").strip().lower()
        if check_guess(word, guess):
            print("Correct!")
            return
        attempts -= 1
        print(f"Wrong! Attempts left: {attempts}")

    print(f"Correct word: {word}")

if __name__ == "__main__":
    play_game()
