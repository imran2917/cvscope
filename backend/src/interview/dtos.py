from pydantic import BaseModel, Field
from typing import Literal


class InterviewCreateSchema(BaseModel):

    target_job_id: int

    experience_level: Literal["fresher", "intermediate", "experienced"]

    question_count: int = Field(..., ge=10, le=30)


from datetime import datetime
class InterviewResponseSchema(BaseModel):

    id: int
    user_id: int
    target_job_id: int
    experience_level: str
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