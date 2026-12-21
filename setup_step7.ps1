$ErrorActionPreference = "Stop"

if (!(Test-Path ".\venv\Scripts\python.exe")) {
    Write-Host "ERROR: Project folder (AI-Student-Learning-System) kholein pehle." -ForegroundColor Red
    return
}

New-Item -ItemType Directory -Force -Path "database" | Out-Null

function Write-ProjectFile($Path, $Content) {
    $parent = Split-Path $Path
    if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    [System.IO.File]::WriteAllText(
        (Join-Path (Get-Location).Path $Path),
        $Content,
        [System.Text.UTF8Encoding]::new($false)
    )
    Write-Host "UPDATED: $Path" -ForegroundColor Green
}

# ---------- 1. SQLite library install ----------
Write-Host "Installing langgraph-checkpoint-sqlite ..." -ForegroundColor Cyan
.\venv\Scripts\python.exe -m pip install langgraph-checkpoint-sqlite

# ---------- 2. requirements.txt ----------
Write-ProjectFile "requirements.txt" @'
langgraph
langgraph-checkpoint-sqlite
langchain-groq
langchain-core
streamlit
python-dotenv
pydantic
'@

# ---------- 3. SQLite checkpoint ----------
Write-ProjectFile "database/checkpoint.py" @'
import os
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

os.makedirs("database", exist_ok=True)

# check_same_thread=False isliye ke Streamlit alag threads use karta hai
conn = sqlite3.connect("database/checkpoints.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)
'@

# ---------- 4. workflow.py (MemorySaver -> SQLite) ----------
Write-ProjectFile "graph/workflow.py" @'
from langgraph.graph import StateGraph, START, END

from database.checkpoint import checkpointer

from graph.state import StudentState
from graph.supervisor import supervisor
from graph.teacher_review import teacher_review

from agents.topic_analyzer import topic_analyzer
from agents.study_planner import study_planner
from agents.explanation_agent import explanation_agent
from agents.quiz_generator import quiz_generator
from agents.evaluation_agent import evaluation_agent

from tools.publish_quiz import publish_quiz


def get_next_agent(state):
    return state["next_agent"]


def build_workflow():
    builder = StateGraph(StudentState)

    builder.add_node("supervisor", supervisor)
    builder.add_node("topic_analyzer", topic_analyzer)
    builder.add_node("study_planner", study_planner)
    builder.add_node("explanation_agent", explanation_agent)
    builder.add_node("quiz_generator", quiz_generator)
    builder.add_node("evaluation_agent", evaluation_agent)
    builder.add_node("teacher_review", teacher_review)
    builder.add_node("publish_quiz", publish_quiz)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        get_next_agent,
        {
            "topic_analyzer": "topic_analyzer",
            "study_planner": "study_planner",
            "explanation_agent": "explanation_agent",
            "quiz_generator": "quiz_generator",
            "evaluation_agent": "evaluation_agent",
            "teacher_review": "teacher_review",
            "publish_quiz": "publish_quiz",
            "end": END
        }
    )

    for node in [
        "topic_analyzer",
        "study_planner",
        "explanation_agent",
        "quiz_generator",
        "teacher_review",
        "publish_quiz"
    ]:
        builder.add_edge(node, "supervisor")

    builder.add_edge("evaluation_agent", END)

    return builder.compile(checkpointer=checkpointer)


graph = build_workflow()
'@

# ---------- 5. main.py (fixed) ----------
Write-ProjectFile "main.py" @'
from uuid import uuid4

from langgraph.types import Command
from graph.workflow import graph


config = {"configurable": {"thread_id": str(uuid4())}}

student_input = {
    "subject": input("Enter subject: "),
    "topic": input("Enter topic: "),
    "preparation_days": int(input("Preparation days: ")),
    "difficulty": input("Difficulty (easy/medium/hard): ").lower(),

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


def is_paused():
    """True agar workflow teacher approval par ruka hua hai."""
    snapshot = graph.get_state(config)
    return any(task.interrupts for task in snapshot.tasks)


print("\nStarting AI Student Learning System...")
result = graph.invoke(student_input, config=config)

# ---------- Teacher approval loop ----------
while is_paused():
    values = graph.get_state(config).values
    quiz = values["generated_quiz"]

    print(f"\n===== TEACHER REVIEW (attempt {values['quiz_attempts']} of 3) =====")
    for i, q in enumerate(quiz, 1):
        print(f"\nQ{i}. {q['question']}")
        for key, text in q["options"].items():
            print(f"   {key}) {text}")

    choice = input("\nApprove quiz? (yes/no): ").lower().strip()
    approved = choice == "yes"
    feedback = "Approved" if approved else input("Teacher feedback: ")

    result = graph.invoke(
        Command(resume={"approved": approved, "feedback": feedback}),
        config=config,
    )

# ---------- Student attempts quiz ----------
if result.get("quiz_published"):
    print("\nQUIZ PUBLISHED! Student, please answer.")

    final_quiz = graph.get_state(config).values["generated_quiz"]
    answers = {}
    for i, q in enumerate(final_quiz, 1):
        print(f"\nQ{i}. {q['question']}")
        for key, text in q["options"].items():
            print(f"   {key}) {text}")
        while True:
            ans = input("Your answer (A/B/C/D): ").upper().strip()
            if ans in ["A", "B", "C", "D"]:
                break
            print("Please type only A, B, C or D.")
        answers[str(i)] = ans

    # FIX: next_agent bhi set karna zaroori hai
    graph.update_state(
        config,
        {"student_answers": answers, "next_agent": "evaluation_agent"},
        as_node="supervisor",
    )
    result = graph.invoke(None, config=config)

    report = result.get("final_report", {})
    ev = report.get("evaluation", {})

    print("\n========== FINAL LEARNING REPORT ==========")
    print("Subject:", report.get("subject"), "| Topic:", report.get("topic"))
    print(f"Score: {ev.get('score')}/{ev.get('total_questions')} ({ev.get('percentage')}%)")
    print("Weak areas:")
    for w in ev.get("weak_areas", []):
        print("  -", w)
    print("Suggestions:")
    for s in ev.get("suggestions", []):
        print("  -", s)

else:
    print("\nQuiz was not published.")
    print("Approval status:", result.get("approval_status"))
    print("Attempts:", result.get("quiz_attempts"))
'@

# ---------- 6. resume_demo.py (restart proof) ----------
Write-ProjectFile "resume_demo.py" @'
import sys
from uuid import uuid4
from langgraph.types import Command
from graph.workflow import graph

THREAD_FILE = "database/last_thread.txt"

if len(sys.argv) < 2 or sys.argv[1] not in ("start", "resume"):
    print("Use: python resume_demo.py start   OR   python resume_demo.py resume")
    sys.exit()

if sys.argv[1] == "start":
    thread_id = str(uuid4())
    with open(THREAD_FILE, "w") as f:
        f.write(thread_id)
    config = {"configurable": {"thread_id": thread_id}}

    graph.invoke({
        "subject": "Python", "topic": "OOP", "preparation_days": 3,
        "difficulty": "easy", "analyzed_topics": [], "study_plan": [],
        "explanations": [], "generated_quiz": [], "approval_status": "",
        "teacher_feedback": "", "quiz_attempts": 0, "quiz_published": False,
        "student_answers": {}, "evaluation_result": {}, "final_report": {},
    }, config=config)

    print("\nWorkflow PAUSED for teacher approval.")
    print("State saved in SQLite. Program is closing now.")

else:
    with open(THREAD_FILE) as f:
        thread_id = f.read().strip()
    config = {"configurable": {"thread_id": thread_id}}

    snap = graph.get_state(config)
    print("Loaded from SQLite. Next step:", snap.next)
    print("Quiz questions found:", len(snap.values["generated_quiz"]))

    result = graph.invoke(
        Command(resume={"approved": True, "feedback": "Approved"}),
        config=config,
    )
    print("Quiz published:", result.get("quiz_published"))
'@

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "STEP 7 DONE: SQLite + fixed main.py ready!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Ab test karein:  python main.py"