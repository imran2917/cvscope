from pydantic import BaseModel, Field, field_validator


class EvaluationResponse(BaseModel):
    score: float = Field(ge=0, le=100)
    feedback: str
    strengths: list[str]
    improvements: list[str]
    skill_scores: dict[str, float] = Field(default_factory=dict)

    @field_validator("skill_scores")
    @classmethod
    def validate_skill_scores(cls, skill_scores: dict[str, float]) -> dict[str, float]:
        for skill, score in skill_scores.items():
            if not 0 <= score <= 100:
                raise ValueError(f"Score for {skill} must be between 0 and 100.")
        return skill_scores


class CommunicationEvaluationResponse(BaseModel):
    clarity: float = Field(ge=0, le=100)
    fluency: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=100)
    relevance: float = Field(ge=0, le=100)
    structure: float = Field(ge=0, le=100)
    feedback: str
