from pydantic import BaseModel, Field, field_validator


class EvaluationResponse(BaseModel):

    score: float = Field(ge=0, le=100)

    feedback: str

    strengths: list[str]

    improvements: list[str]

    skill_scores: dict[str, float] = Field(default_factory=dict)

    @field_validator("skill_scores")
    @classmethod
    def validate_skill_scores(cls, skill_scores):

        for skill, score in skill_scores.items():

            if score < 0 or score > 100:
                raise ValueError(
                    f"Score for {skill} must be between 0 and 100."
                )

        return skill_scores