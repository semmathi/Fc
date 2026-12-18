"""
Role prompting and system instructions using OpenRouter.
The system message establishes the assistant's role, tone and response constraints.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
MODEL_ID = "google/gemini-3.8-flash"

def explain_concept(concept: str) -> str:
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )
    system_instruction = (
        "You are an encouraging computer science teacher. "
        "Explain technical concepts using simple everyday analogies. "
        "Keep the explanation under four sentences and avoid unnecessary jargon."
    )
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": f"Explain: {concept}"},
        ],
        temperature=0.7,
        max_tokens=300
    )
    return response.choices[0].message.content.strip()

if __name__ == "__main__":
    print(explain_concept("API Rate Limiting"))
