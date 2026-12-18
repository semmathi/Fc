"""Generate and validate structured JSON using OpenRouter and Pydantic."""
import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()
MODEL_ID = "google/gemini-3.8-flash"

class Recipe(BaseModel):
    title: str = Field(description="Name of the dish")
    prep_time_minutes: int = Field(description="Preparation time in minutes")
    ingredients: list[str] = Field(description="List of ingredients with quantities")
    steps: list[str] = Field(description="Ordered cooking instructions")

    @classmethod
    def generate_recipe(cls, ingredients_on_hand: str) -> "Recipe":
        client = OpenAI(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
        )
        schema_json = json.dumps(cls.model_json_schema(), indent=2)
        system_prompt = (
            "You are a helpful chef. Respond only with valid JSON matching this schema:\n"
            f"{schema_json}"
        )
        user_prompt = (
            "Create a quick weeknight dinner recipe using mainly these ingredients: "
            f"{ingredients_on_hand}."
        )
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=300
        )
        content = response.choices[0].message.content
        return cls.model_validate_json(content)

if __name__ == "__main__":
    recipe = Recipe.generate_recipe("green peas, spinach, garlic, tomatoes, olive oil")
    print(recipe.model_dump_json(indent=2))
