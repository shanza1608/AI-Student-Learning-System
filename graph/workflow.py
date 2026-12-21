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