import json
import uuid

import streamlit as st
from langgraph.types import Command

from graph.workflow import graph

st.set_page_config(
    page_title="AI Student Learning System",
    page_icon="ðŸŽ“",
    layout="wide",
)


# ---------- helper functions ----------
def cfg(thread_id):
    return {"configurable": {"thread_id": thread_id}}


def get_values(thread_id):
    return graph.get_state(cfg(thread_id)).values or {}


def is_paused(thread_id):
    """True agar workflow teacher approval par ruka hua hai."""
    snapshot = graph.get_state(cfg(thread_id))
    return any(task.interrupts for task in snapshot.tasks)


def fix_math(text):
    """LLM ka \( \) math Streamlit ke $ $ mein badalta hai."""
    return str(text).replace("\\(", "$").replace("\\)", "$")


def show_learning_material(values):
    tab1, tab2, tab3 = st.tabs(["Important Concepts", "Study Plan", "Explanations"])

    with tab1:
        for c in values.get("analyzed_topics", []):
            st.markdown(
                f"**{c.get('concept')}** ({c.get('difficulty')}): {c.get('description')}"
            )

    with tab2:
        for d in values.get("study_plan", []):
            with st.expander(f"Day {d.get('day')}: {d.get('goal')}"):
                for task in d.get("tasks", []):
                    st.write("- " + str(task))

    with tab3:
        for e in values.get("explanations", []):
            with st.expander(e.get("concept", "Concept")):
                st.write(e.get("explanation"))
                st.info("Example: " + str(e.get("example")))


def show_quiz_for_teacher(quiz):
    for i, q in enumerate(quiz, 1):
        st.markdown(f"**Q{i}. {fix_math(q['question'])}**")
        for key, text in q["options"].items():
            mark = "  âœ…" if key == q["correct_answer"] else ""
            st.write(f"{key}) {fix_math(text)}{mark}")
        st.caption("Explanation: " + fix_math(q.get("explanation", "")))
        st.divider()


def show_report(values):
    report = values["final_report"]
    ev = report["evaluation"]

    st.subheader("ðŸ“„ Final Learning Report")
    col1, col2 = st.columns(2)
    col1.metric("Score", f"{ev['score']} / {ev['total_questions']}")
    col2.metric("Percentage", f"{ev['percentage']:.0f}%")

    st.markdown("**Weak areas**")
    if ev["weak_areas"]:
        for w in ev["weak_areas"]:
            st.write("- " + fix_math(w))
    else:
        st.success("No weak areas. Excellent work!")

    st.markdown("**Improvement suggestions**")
    for s in ev["suggestions"]:
        st.write("- " + fix_math(s))

    st.download_button(
        "Download report (JSON)",
        json.dumps(report, indent=2),
        file_name="learning_report.json",
        mime="application/json",
    )


# ---------- Student page ----------
def student_page():
    st.header("ðŸ‘©â€ðŸŽ“ Student")
    thread_id = st.session_state.get("thread_id")

    # Screen 1: input form
    if not thread_id:
        with st.form("start_form"):
            subject = st.text_input("Subject", "Python")
            topic = st.text_input("Topic", "Object-Oriented Programming (OOP)")
            days = st.number_input("Preparation days", 1, 30, 5)
            difficulty = st.selectbox("Difficulty", ["easy", "medium", "hard"])
            start = st.form_submit_button("Start Learning")

        if start:
            if not subject.strip() or not topic.strip():
                st.warning("Please enter subject and topic.")
                return

            new_id = str(uuid.uuid4())
            student_input = {
                "subject": subject.strip(),
                "topic": topic.strip(),
                "preparation_days": int(days),
                "difficulty": difficulty,
                "analyzed_topics": [],
                "study_plan": [],
                "explanations": [],
                "generated_quiz": [],
                "approval_status": "",
                "teacher_feedback": "",
                "quiz_attempts": 0,
                "quiz_published": False,
                "student_answers": {},
                "evaluation_result": {},
                "final_report": {},
            }
            try:
                with st.spinner("AI agents are working... (30 to 60 seconds)"):
                    graph.invoke(student_input, config=cfg(new_id))
                st.session_state.thread_id = new_id
                st.rerun()
            except Exception as error:
                st.error(f"Something went wrong: {error}")
        return

    # Screen 2 onwards
    values = get_values(thread_id)

    st.caption("Your Session ID (teacher ko ye dein):")
    st.code(thread_id)
    st.button("ðŸ”„ Refresh status")

    show_learning_material(values)
    st.divider()

    # 1. Report ready
    if values.get("final_report"):
        show_report(values)
        return

    # 2. Quiz published: student attempts
    if values.get("quiz_published"):
        st.subheader("ðŸ“ Quiz")
        quiz = values["generated_quiz"]

        with st.form("quiz_form"):
            answers = {}
            for i, q in enumerate(quiz, 1):
                answers[str(i)] = st.radio(
                    f"Q{i}. {fix_math(q['question'])}",
                    list(q["options"].keys()),
                    format_func=lambda k, q=q: f"{k}) {fix_math(q['options'][k])}",
                    index=None,
                    key=f"{thread_id}_q{i}",
                )
            submitted = st.form_submit_button("Submit answers")

        if submitted:
            if None in answers.values():
                st.warning("Please answer all questions.")
            else:
                try:
                    with st.spinner("Evaluation Agent is checking your answers..."):
                        graph.update_state(
                            cfg(thread_id),
                            {
                                "student_answers": answers,
                                "next_agent": "evaluation_agent",
                            },
                            as_node="supervisor",
                        )
                        graph.invoke(None, config=cfg(thread_id))
                    st.rerun()
                except Exception as error:
                    st.error(f"Evaluation failed: {error}")
        return

    # 3. Waiting for teacher
    if is_paused(thread_id):
        st.warning(
            f"â³ Quiz (attempt {values.get('quiz_attempts', 1)} of 3) is waiting for "
            "teacher approval. Ask the teacher to open the Teacher page, then press Refresh."
        )
        return

    # 4. Rejected 3 times
    if values.get("approval_status") == "rejected":
        st.error("The quiz was rejected 3 times. Workflow stopped. Start a new session.")
        return

    st.info("Workflow is in progress. Press Refresh.")


# ---------- Teacher page ----------
def teacher_page():
    st.header("ðŸ‘¨â€ðŸ« Teacher / Admin")
    thread_id = st.text_input(
        "Student Session ID", value=st.session_state.get("thread_id", "")
    ).strip()

    if not thread_id:
        st.info("Paste the student's Session ID.")
        return

    values = get_values(thread_id)
    if not values:
        st.error("Session not found.")
        return

    if not is_paused(thread_id):
        st.info("No quiz is waiting for approval in this session.")
        st.write("Approval status:", values.get("approval_status") or "none")
        st.write("Quiz published:", values.get("quiz_published", False))
        return

    st.subheader(
        f"Quiz review (attempt {values.get('quiz_attempts')} of 3) "
        f"- {values['subject']} / {values['topic']}"
    )
    show_quiz_for_teacher(values["generated_quiz"])

    feedback = st.text_input("Feedback (needed if you reject)")
    col1, col2 = st.columns(2)

    if col1.button("âœ… Approve quiz", type="primary"):
        try:
            with st.spinner("Publishing quiz..."):
                graph.invoke(
                    Command(resume={"approved": True, "feedback": "Approved"}),
                    config=cfg(thread_id),
                )
            st.rerun()
        except Exception as error:
            st.error(f"Error: {error}")

    if col2.button("âŒ Reject quiz"):
        if not feedback.strip():
            st.warning("Please write feedback so the AI can improve the quiz.")
        else:
            try:
                with st.spinner("Quiz Generator is making a new quiz..."):
                    graph.invoke(
                        Command(resume={"approved": False, "feedback": feedback}),
                        config=cfg(thread_id),
                    )
                st.rerun()
            except Exception as error:
                st.error(f"Error: {error}")


# ---------- Main ----------
st.title("ðŸŽ“ AI Student Learning & Exam Preparation System")

role = st.sidebar.radio("Select role", ["Student", "Teacher"])

if st.sidebar.button("Start a new session"):
    st.session_state.pop("thread_id", None)
    st.rerun()

st.sidebar.caption("Built with LangGraph, Groq and SQLite checkpointing.")

if role == "Student":
    student_page()
else:
    teacher_page()