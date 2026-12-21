
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv(override=True)

api_key = os.getenv("GROQ_API_KEY")

if not api_key or api_key == "PASTE_YOUR_GROQ_API_KEY_HERE":
    raise ValueError("Please add your Groq API key in .env")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.3,
    api_key=api_key
)
