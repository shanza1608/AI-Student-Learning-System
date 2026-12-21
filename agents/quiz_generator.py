from utils.ai_helper import ask_ai, extract_json


def quiz_generator(state):
    prompt = f"""
    Generate exactly 5 MCQs.

    Subject: {state['subject']}
    Topic: {state['topic']}
    Difficulty: {state['difficulty']}
    Concepts: {state['analyzed_topics']}
    Teacher feedback: {state.get('teacher_feedback', '')}

    Every question needs four options and one correct answer.

    Return JSON:
    {{
      "quiz": [
        {{
          "question": "Question",
          "options": {{
            "A": "Option A",
            "B": "Option B",
            "C": "Option C",
            "D": "Option D"
          }},
          "correct_answer": "A",
          "explanation": "Explanation"
        }}
      ]
    }}
    """

    data = extract_json(ask_ai(prompt))

    if len(data["quiz"]) != 5:
        raise ValueError("Quiz must contain exactly 5 questions")

    for question in data["quiz"]:
        if question["correct_answer"] not in ["A", "B", "C", "D"]:
            raise ValueError("Invalid correct answer")

    return {
        "generated_quiz": data["quiz"],
        "quiz_attempts": state.get("quiz_attempts", 0) + 1,
        "approval_status": "pending"
    }