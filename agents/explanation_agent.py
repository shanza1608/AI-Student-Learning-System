from utils.ai_helper import ask_ai, extract_json


def explanation_agent(state):
    prompt = f"""
    Explain these concepts in simple language
    with practical examples.

    Subject: {state['subject']}
    Topic: {state['topic']}
    Concepts: {state['analyzed_topics']}

    Return JSON:
    {{
      "explanations": [
        {{
          "concept": "Name",
          "explanation": "Simple explanation",
          "example": "Practical example"
        }}
      ]
    }}
    """

    data = extract_json(ask_ai(prompt))
    return {"explanations": data["explanations"]}