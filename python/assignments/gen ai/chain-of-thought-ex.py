"""
Chain-of-Thought style prompting using OpenRouter.
The prompt asks for a concise explanation of the key steps, not private internal reasoning.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
MODEL_ID = "google/gemini-3.8-flash"

def solve_with_cot(problem: str) -> str:
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )
    prompt = f"""Solve the problem. Explain the key steps clearly and verify the result.
Give the final answer separately.

Problem:
{problem}

Format:
Explanation:
<brief, clear steps>

Final Answer: <answer>"""
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300
    )
    return response.choices[0].message.content.strip()

if __name__ == "__main__":
    word_problem = (
        "A bakery sells muffins in boxes of 6 for $15 and single muffins for $3 each. "
        "A customer has $40 and wants to buy the maximum number of muffins possible. "
        "How many muffins can they buy, and how much change will they have left?"
    )
    print(solve_with_cot(word_problem))
