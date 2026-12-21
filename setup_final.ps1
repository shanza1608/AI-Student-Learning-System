$ErrorActionPreference = "Stop"

if (!(Test-Path ".\venv\Scripts\python.exe")) {
    Write-Host "ERROR: Project folder (AI-Student-Learning-System) mein chalayein." -ForegroundColor Red
    return
}

function Write-ProjectFile($Path, $Content) {
    $parent = Split-Path $Path
    if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    [System.IO.File]::WriteAllText(
        (Join-Path (Get-Location).Path $Path),
        $Content,
        [System.Text.UTF8Encoding]::new($false)
    )
    Write-Host "CREATED/UPDATED: $Path" -ForegroundColor Green
}

Write-Host "Installing pytest ..." -ForegroundColor Cyan
.\venv\Scripts\python.exe -m pip install pytest

# ---------------------------------------------
# ERROR HANDLING: LLM ka kharab JSON ho to 3 baar retry
# ---------------------------------------------
Write-ProjectFile "utils/ai_helper.py" @'
import json
import re
import time

from config import llm


def extract_json(response: str):
    text = response.strip()

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if not match:
        raise ValueError("AI did not return valid JSON")

    return json.loads(match.group())


def ask_ai(prompt: str, retries: int = 3) -> str:
    """LLM ko call karta hai. Jawab valid JSON na ho to dobara try karta hai."""
    last_error = None

    for attempt in range(retries):
        try:
            response = llm.invoke(prompt).content
            extract_json(response)  # sirf check karta hai ke JSON theek hai
            return response
        except Exception as error:
            last_error = error
            print(f"AI call failed (try {attempt + 1}/{retries}): {error}")
            time.sleep(2 * (attempt + 1))

    raise RuntimeError(f"AI failed after {retries} tries: {last_error}")
'@

# ---------------------------------------------
# STREAMLIT FRONTEND
# ---------------------------------------------
Write-ProjectFile "app.py" @'
import json
import uuid

import streamlit as st
from langgraph.types import Command

from graph.workflow import graph

st.set_page_config(
    page_title="AI Student Learning System",
    page_icon="🎓",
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
            mark = "  ✅" if key == q["correct_answer"] else ""
            st.write(f"{key}) {fix_math(text)}{mark}")
        st.caption("Explanation: " + fix_math(q.get("explanation", "")))
        st.divider()


def show_report(values):
    report = values["final_report"]
    ev = report["evaluation"]

    st.subheader("📄 Final Learning Report")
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
    st.header("👩‍🎓 Student")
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
    st.button("🔄 Refresh status")

    show_learning_material(values)
    st.divider()

    # 1. Report ready
    if values.get("final_report"):
        show_report(values)
        return

    # 2. Quiz published: student attempts
    if values.get("quiz_published"):
        st.subheader("📝 Quiz")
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
            f"⏳ Quiz (attempt {values.get('quiz_attempts', 1)} of 3) is waiting for "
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
    st.header("👨‍🏫 Teacher / Admin")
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

    if col1.button("✅ Approve quiz", type="primary"):
        try:
            with st.spinner("Publishing quiz..."):
                graph.invoke(
                    Command(resume={"approved": True, "feedback": "Approved"}),
                    config=cfg(thread_id),
                )
            st.rerun()
        except Exception as error:
            st.error(f"Error: {error}")

    if col2.button("❌ Reject quiz"):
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
st.title("🎓 AI Student Learning & Exam Preparation System")

role = st.sidebar.radio("Select role", ["Student", "Teacher"])

if st.sidebar.button("Start a new session"):
    st.session_state.pop("thread_id", None)
    st.rerun()

st.sidebar.caption("Built with LangGraph, Groq and SQLite checkpointing.")

if role == "Student":
    student_page()
else:
    teacher_page()
'@

# ---------------------------------------------
# TESTS (bina LLM ke, internet ki zaroorat nahi)
# ---------------------------------------------
Write-ProjectFile "tests/test_supervisor.py" @'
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
'@

Write-ProjectFile "tests/test_publish_tool.py" @'
import pytest
from tools.publish_quiz import publish_quiz


def test_publish_works_when_approved():
    assert publish_quiz({"approval_status": "approved"}) == {"quiz_published": True}


def test_publish_blocked_when_rejected():
    with pytest.raises(PermissionError):
        publish_quiz({"approval_status": "rejected"})


def test_publish_blocked_when_pending():
    with pytest.raises(PermissionError):
        publish_quiz({"approval_status": "pending"})
'@

# ---------------------------------------------
# README
# ---------------------------------------------
Write-ProjectFile "README.md" @'
# AI Student Learning & Exam Preparation System

A supervisor-based multi-agent system built with LangGraph, Groq (Llama 3.3),
SQLite checkpointing and a Streamlit frontend, with a human-in-the-loop
teacher approval step.

## What it does
A student enters a subject, topic, preparation days and difficulty. Five agents
create concepts, a study plan, explanations and a quiz. A teacher approves or
rejects the quiz. The student attempts it and gets a learning report.

## Architecture
Student input -> Supervisor -> Topic Analyzer -> Study Planner -> Explanation Agent
-> Quiz Generator -> Teacher approval (interrupt) -> publish_quiz tool
-> Student attempts quiz -> Evaluation Agent -> Final report

| Part | File |
|---|---|
| Custom state schema | graph/state.py |
| Supervisor (routing) | graph/supervisor.py |
| Workflow (nodes + edges) | graph/workflow.py |
| Human approval (interrupt) | graph/teacher_review.py |
| Critical tool | tools/publish_quiz.py |
| SQLite checkpointing | database/checkpoint.py |
| 5 agents | agents/ |
| Frontend | app.py |
| Console demo | main.py |

## Setup
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

Create a .env file with this line:

    GROQ_API_KEY=your_key_here

## Run
    streamlit run app.py

Console version: python main.py

## Tests
    python -m pytest tests -q

## Human-in-the-loop
After the quiz is generated the workflow pauses with interrupt(). The teacher
approves or rejects. The publish_quiz tool runs only after approval. A rejection
sends feedback back to the Quiz Generator (maximum 3 attempts). The workflow
resumes with Command(resume=...).

## Checkpointing
Every step is saved in database/checkpoints.db (SQLite). Run
"python resume_demo.py start" and then "python resume_demo.py resume" to see that
the workflow continues after the program was closed.
'@

Write-Host ""
Write-Host "Running tests ..." -ForegroundColor Cyan
.\venv\Scripts\python.exe -m pytest tests -q

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "STEP 9 + 10 FILES READY!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Frontend chalane ke liye:  streamlit run app.py"