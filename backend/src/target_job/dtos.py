
from pydantic import BaseModel, Field, ConfigDict
from typing import List


class TargetJobSchema(BaseModel):

    role_title: str = Field(
        ...,
        min_length=2,
        description="Target Job Title"
    )
    seniority_level : str = Field(..., description = "Target Job Experience ")
    role_description: str = Field(
        ...,
        min_length=10,
        description="Target Job Description"
    )

    role_skills: List[str] = Field(
        ...,
        min_length=1,
        description="Required Skills"
    )

    target_job_descriptions: List[str] = Field(
        default_factory=list,
        description="Target Job Descriptions"
    )
class TargetJobResponseSchema(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    role_title: str
    seniority_level : str | None = None
    role_description: str
    role_skills: List[str]
    target_job_descriptions: List[str]
    user_id: int
