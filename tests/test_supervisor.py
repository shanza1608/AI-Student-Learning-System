from graph.supervisor import supervisor


def nxt(state):
    return supervisor(state)["next_agent"]


def test_starts_with_topic_analyzer():
    assert nxt({}) == "topic_analyzer"


def test_goes_to_study_planner():
    assert nxt({"analyzed_topics": [1]}) == "study_planner"


def test_goes_to_explanation_agent():
    assert nxt({"analyzed_topics": [1], "study_plan": [1]}) == "explanation_agent"


def test_goes_to_quiz_generator():
    state = {"analyzed_topics": [1], "study_plan": [1], "explanations": [1]}
    assert nxt(state) == "quiz_generator"


def test_pending_quiz_goes_to_teacher():
    state = {
        "analyzed_topics": [1], "study_plan": [1], "explanations": [1],
        "generated_quiz": [1], "approval_status": "pending",
    }
    assert nxt(state) == "teacher_review"


def test_approved_quiz_gets_published():
    state = {
        "analyzed_topics": [1], "study_plan": [1], "explanations": [1],
        "generated_quiz": [1], "approval_status": "approved",
        "quiz_published": False,
    }
    assert nxt(state) == "publish_quiz"


def test_rejected_quiz_regenerates():
    state = {
        "analyzed_topics": [1], "study_plan": [1], "explanations": [1],
        "generated_quiz": [1], "approval_status": "rejected", "quiz_attempts": 1,
    }
    assert nxt(state) == "quiz_generator"


def test_rejected_three_times_stops():
    state = {
        "analyzed_topics": [1], "study_plan": [1], "explanations": [1],
        "generated_quiz": [1], "approval_status": "rejected", "quiz_attempts": 3,
    }
    assert nxt(state) == "end"


def test_student_answers_go_to_evaluation():
    assert nxt({"student_answers": {"1": "A"}}) == "evaluation_agent"