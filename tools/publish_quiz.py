def publish_quiz(state):
    if state.get("approval_status") != "approved":
        raise PermissionError(
            "Teacher approval required before publishing!"
        )

    print("Quiz published successfully!")

    return {"quiz_published": True}