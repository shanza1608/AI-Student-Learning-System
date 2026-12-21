import os
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

os.makedirs("database", exist_ok=True)

# check_same_thread=False isliye ke Streamlit alag threads use karta hai
conn = sqlite3.connect("database/checkpoints.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)