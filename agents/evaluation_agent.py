from utils.ai_helper import ask_ai, extract_json


def evaluation_agent(state):
    # Calculate score using actual answer keys.
    quiz = state["generated_quiz"]
    answers = state["student_answers"]

    score = 0
    weak_areas = []

    for index, question in enumerate(quiz, 1):
        answer = answers.get(str(index), "").upper()

        if answer == question["correct_answer"]:
            score += 1
        else:
            weak_areas.append(
                question.get("question", "Unknown concept")
            )

    percentage = (score / len(quiz)) * 100

    prompt = f"""
    Give student improvement suggestions.

    Subject: {state['subject']}
    Topic: {state['topic']}
    Score: {score}/{len(quiz)}
    Weak areas: {weak_areas}

    Return JSON:
    {{
      "suggestions": ["Suggestion 1", "Suggestion 2"]
    }}
    """

    suggestions = extract_json(ask_ai(prompt))

    result = {
        "score": score,
        "total_questions": len(quiz),
        "percentage": percentage,
        "weak_areas": weak_areas,
        "suggestions": suggestions["suggestions"]
    }

    report = {
        "subject": state["subject"],
        "topic": state["topic"],
        "study_plan": state["study_plan"],
        "important_concepts": state["analyzed_topics"],
        "explanations": state["explanations"],
        "evaluation": result
    }

    return {
        "evaluation_result": result,
        "final_report": report
    }