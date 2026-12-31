from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class InterviewCreateSchema(BaseModel):
    target_job_id: int
    experience_level: Literal["fresher", "intermediate", "experienced"]
    question_count: int = Field(..., ge=10, le=30)


class InterviewResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    target_job_id: int
    experience_level: str
    question_count: int
    status: str
    created_at: datetime


class InterviewMessageCreateSchema(BaseModel):
    interview_id: int
    submission_id: str = Field(..., min_length=1, max_length=100)
    message: str


class InterviewStartSchema(BaseModel):
    interview_id: int


class InterviewStreamSchema(BaseModel):
    action: Literal["start", "answer"]
    interview_id: int
    message: Optional[str] = None
    submission_id: Optional[str] = None
