
from langgraph.config import get_stream_writer

from src.ai.llm import llm


def stream_llm_response(prompt: str) -> str:

    writer = get_stream_writer()

    response_parts = []

    for chunk in llm.stream(prompt):

        content = chunk.content

        if not isinstance(content, str) or not content:
            continue

        response_parts.append(content)

        writer({
            "type": "text",
            "content": content
        })

    return "".join(response_parts).strip()
