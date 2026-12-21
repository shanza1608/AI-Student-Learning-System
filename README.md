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