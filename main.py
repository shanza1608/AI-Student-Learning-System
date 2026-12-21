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