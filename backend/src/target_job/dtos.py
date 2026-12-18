from pydantic import BaseModel, field_validator, Field, ConfigDict
from pathlib import Path
from typing import List, Optional

class TargetJobSchema(BaseModel):
    role_title : str = Field(..., min_length=2, description="Target Job Title")
    role_description : str = Field(..., min_length= 10, description="Target Job Description")
    role_skills : List[str] = Field(..., min_length=1, description = "List of Required Skills")
    target_job_descriptions : List[str] = Field(
        default_factor = list,
        description = "Target Jobs Descriptions"
    )
    cv_path : Optional[Path] = Field(..., description = "Path to Upload Pdf")
    cv_text : Optional[str] = Field(default = None, description="Extracted text from the pdf")
    @field_validator("cv_path")
    @classmethod
    def check_is_pdf(cls, v: Path) -> Path:
        if v.suffix.lower() != ".pdf":
            raise ValueError("CV file must be a .pdf file")
        return v


class TargetJobResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role_title: str
    role_description: str
    role_skills: List[str]
    target_job_descriptions: List[str]
    cv_path: Optional[str] = None
    user_id: int