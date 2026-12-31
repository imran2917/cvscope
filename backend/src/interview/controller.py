"""Thin controller facade delegating interview operations to service.py."""

from src.interview.service import (
    create_interview,
    delete_interview,
    end_interview,
    get_interview_history,
    get_interview_report,
    resume_interview,
    save_user_message,
    start_interview,
    stream_interview,
    transcribe_interview_audio,
)

__all__ = [
    "create_interview",
    "delete_interview",
    "end_interview",
    "get_interview_history",
    "get_interview_report",
    "resume_interview",
    "save_user_message",
    "start_interview",
    "stream_interview",
    "transcribe_interview_audio",
]
