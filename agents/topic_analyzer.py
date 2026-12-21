from utils.ai_helper import ask_ai, extract_json


def topic_analyzer(state):
    prompt = f"""
    Analyze this subject and topic.

    Subject: {state['subject']}
    Topic: {state['topic']}
    Difficulty: {state['difficulty']}

    Identify 5 important concepts.
    Sort them by easy, medium and hard.

    Return JSON:
    {{
      "topics": [
        {{
          "concept": "Name",
          "difficulty": "easy",
          "description": "Description"
        }}
      ]
    }}
    """

    data = extract_json(ask_ai(prompt))
    return {"analyzed_topics": data["topics"]}