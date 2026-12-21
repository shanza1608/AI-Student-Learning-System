from langgraph.types import interrupt


def teacher_review(state):
    decision = interrupt({
        "message": "Teacher approval required",
        "quiz": state["generated_quiz"],
        "attempt": state["quiz_attempts"],
        "maximum_attempts": 3
    })

    return {
        "approval_status": (
            "approved" if decision["approved"] else "rejected"
        ),
        "teacher_feedback": decision.get("feedback", "")
    }