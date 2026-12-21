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