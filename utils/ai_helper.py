import json
import re
import time

from config import llm


def extract_json(response: str):
    text = response.strip()

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if not match:
        raise ValueError("AI did not return valid JSON")

    return json.loads(match.group())


def ask_ai(prompt: str, retries: int = 3) -> str:
    """LLM ko call karta hai. Jawab valid JSON na ho to dobara try karta hai."""
    last_error = None

    for attempt in range(retries):
        try:
            response = llm.invoke(prompt).content
            extract_json(response)  # sirf check karta hai ke JSON theek hai
            return response
        except Exception as error:
            last_error = error
            print(f"AI call failed (try {attempt + 1}/{retries}): {error}")
            time.sleep(2 * (attempt + 1))

    raise RuntimeError(f"AI failed after {retries} tries: {last_error}")