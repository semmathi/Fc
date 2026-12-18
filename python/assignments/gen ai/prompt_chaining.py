"""
Prompt chaining using OpenRouter.
The output from the first model call becomes the input to the second call.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
MODEL_ID = "google/gemini-3.8-flash"

def run_prompt_chain(raw_notes: str) -> dict[str, str]:
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )

    step1_prompt = (
        "Extract a clean bulleted list of action items, including owners when mentioned, "
        f"from these meeting notes:\n\n{raw_notes}"
    )
    action_items = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": step1_prompt}],
    ).choices[0].message.content.strip()

    step2_prompt = (
        "Write a polite, concise team follow-up email summarizing these action items. "
        f"Include a clear subject line.\n\n{action_items}"
    )
    email_draft = client.chat.completions.create(
        model=MODEL_ID,
        messages=[{"role": "user", "content": step2_prompt}],
        max_tokens=300
    ).choices[0].message.content.strip()

    return {"action_items": action_items, "email_draft": email_draft}

if __name__ == "__main__":
    notes = (
        "Launch sync: Maya will finalize the landing page copy by Wednesday. "
        "Devon needs to run load tests on the checkout API before Friday. "
        "We also agreed to schedule a quick QA review next Monday morning."
    )
    result = run_prompt_chain(notes)
    print("=== Step 1: Extracted Action Items ===")
    print(result["action_items"])
    print("\n=== Step 2: Follow-up Email ===")
    print(result["email_draft"])
