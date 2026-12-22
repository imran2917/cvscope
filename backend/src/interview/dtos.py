from pydantic import BaseModel, Field
from typing import Literal


class InterviewCreateSchema(BaseModel):

    target_job_id: int

    interview_type: Literal["technical", "behavioral", "mixed"]

    difficulty: Literal["easy", "medium", "hard"]

    question_count: int = Field(..., ge=1, le=30)

from datetime import datetime


class InterviewResponseSchema(BaseModel):

    id: int
    user_id: int
    target_job_id: int
    interview_type: str
    difficulty: str
    question_count: int
    status: str
    created_at: datetime

    model_config = {
        "from_attributes": True
    }

class InterviewMessageCreateSchema(BaseModel):

    interview_id: int

    submission_id: str = Field(..., min_length=1, max_length=100)

    message: str

class InterviewStartSchema(BaseModel):

    interview_id: int