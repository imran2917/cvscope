import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# Find the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Load the root .env file
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(ENV_FILE)

# Get Groq API key
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Create Groq language model
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.7,
    api_key=GROQ_API_KEY
)