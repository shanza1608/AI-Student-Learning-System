def supervisor(state):

    if state.get("student_answers"):
        next_agent = "evaluation_agent"

    elif not state.get("analyzed_topics"):
        next_agent = "topic_analyzer"

    elif not state.get("study_plan"):
        next_agent = "study_planner"

    elif not state.get("explanations"):
        next_agent = "explanation_agent"

    elif not state.get("generated_quiz"):
        next_agent = "quiz_generator"

    elif state.get("approval_status") == "rejected":
        if state.get("quiz_attempts", 0) < 3:
            next_agent = "quiz_generator"
        else:
            next_agent = "end"

    elif state.get("approval_status") == "pending":
        next_agent = "teacher_review"

    elif state.get("approval_status") == "approved":
        if not state.get("quiz_published"):
            next_agent = "publish_quiz"
        else:
            next_agent = "end"

    else:
        next_agent = "end"

    print("Supervisor selected:", next_agent)

    return {"next_agent": next_agent}