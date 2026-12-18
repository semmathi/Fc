"""
Few-shot prompting using OpenRouter.
Examples demonstrate the expected ticket category and priority format.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
MODEL_ID = "google/gemini-3.8-flash"

def extract_support_tag(ticket: str) -> str:
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )
    prompt = f"""Categorize the customer support ticket into one tag and assign a priority (High/Medium/Low).

Example 1:
Ticket: "I was charged twice for my monthly subscription."
Output: Tag: Billing | Priority: High

Example 2:
Ticket: "How do I change my profile picture?"
Output: Tag: Account | Priority: Low

Example 3:
Ticket: "The mobile app crashes every time I open the settings page."
Output: Tag: Bug | Priority: High

Now process this ticket:
Ticket: "{ticket}"
Output:"""
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300
    )
    return response.choices[0].message.content.strip()

if __name__ == "__main__":
    new_ticket = "My discount code isn't applying during checkout."
    print(f"Ticket: {new_ticket}")
    print(extract_support_tag(new_ticket))
