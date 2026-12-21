from utils.ai_helper import ask_ai, extract_json


def study_planner(state):
    prompt = f"""
    Create a study plan.

    Subject: {state['subject']}
    Topic: {state['topic']}
    Days: {state['preparation_days']}
    Difficulty: {state['difficulty']}

    Concepts: {state['analyzed_topics']}

    Return JSON:
    {{
      "study_plan": [
        {{
          "day": 1,
          "tasks": ["Task 1", "Task 2"],
          "goal": "Learning goal"
        }}
      ]
    }}

    Create exactly {state['preparation_days']} days.
    """

    data = extract_json(ask_ai(prompt))
    return {"study_plan": data["study_plan"]}