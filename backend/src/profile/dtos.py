from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional


class ProfileSchema(BaseModel):

    skills: List[str] = Field(
        default_factory=list,
        description="Professional Skills"
    )

    professional_description: Optional[str] = Field(
        default=None,
        description="Professional Background and Career Goals"
    )


class ProfileResponseSchema(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    cv_path: Optional[str] = None
    cv_text: Optional[str] = None
    skills: List[str]
    professional_description: Optional[str] = None
    user_id: int
