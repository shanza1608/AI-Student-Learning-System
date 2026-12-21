from typing import TypedDict, List, Dict, Any


class StudentState(TypedDict, total=False):
    subject: str
    topic: str
    preparation_days: int
    difficulty: str

    analyzed_topics: List[Dict[str, Any]]
    study_plan: List[Dict[str, Any]]
    explanations: List[Dict[str, Any]]
    generated_quiz: List[Dict[str, Any]]

    approval_status: str
    teacher_feedback: str
    quiz_attempts: int
    quiz_published: bool

    student_answers: Dict[str, str]
    evaluation_result: Dict[str, Any]
    final_report: Dict[str, Any]

    next_agent: str
    error: str