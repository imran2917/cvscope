from langchain_groq import ChatGroq

from src.utils.settings import settings

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.7,
    api_key=settings.GROQ_API_KEY,
)
