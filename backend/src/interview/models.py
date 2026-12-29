from src.utils.db import Base
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func, JSON, Float

class InterviewModel(Base):
    __tablename__ = "interview"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("user_table.id", ondelete="CASCADE"), nullable=False)

    target_job_id = Column(Integer, ForeignKey("target_job.id", ondelete="CASCADE"), nullable= False)
    experience_level = Column(String(20), nullable=False)
    question_count = Column(Integer, nullable = False)

    status = Column(String(20), default = "pending")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

class InterviewMessageModel(Base):

    __tablename__ = "interview_message"

    id = Column(Integer, primary_key=True, index=True)

    interview_id = Column(
        Integer,
        ForeignKey("interview.id", ondelete="CASCADE"),
        nullable=False
    )
    submission_id = Column(
    String(100),
    unique=True,
    nullable=True
)
    sender = Column(String(20), nullable=False)

    message = Column(String, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


class InterviewEvaluationModel(Base):

    __tablename__ = "interview_evaluation"

    id = Column(Integer, primary_key=True, index=True)

    interview_id = Column(
        Integer,
        ForeignKey("interview.id", ondelete="CASCADE"),
        nullable=False
    )

    message_id = Column(
        Integer,
        ForeignKey("interview_message.id", ondelete="CASCADE"),
        nullable=False
    )

    score = Column(Float, nullable=False)

    feedback = Column(String, nullable=False)

    strengths = Column(JSON, nullable=False)

    improvements = Column(JSON, nullable=False)

    skill_scores = Column(JSON, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

class InterviewCommunicationEvaluationModel(Base):
    __tablename__ = "interview_communication_evaluation"

    id = Column(Integer, primary_key=True, index=True)

    interview_id = Column(
        Integer,
        ForeignKey("interview.id", ondelete="CASCADE"),
        nullable=False
    )

    message_id = Column(
        Integer,
        ForeignKey("interview_message.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    clarity = Column(Float, nullable=False)
    fluency = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    relevance = Column(Float, nullable=False)
    structure = Column(Float, nullable=False)

    feedback = Column(String, nullable=False)

    created_at = Column(DateTime, server_default=func.now())


class InterviewReportModel(Base):

    __tablename__ = "interview_report"

    id = Column(Integer, primary_key=True, index=True)

    interview_id = Column(
        Integer,
        ForeignKey("interview.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    overall_score = Column(Float, nullable=False)

    strengths = Column(JSON, nullable=False)

    weaknesses = Column(JSON, nullable=False)

    skill_analysis = Column(JSON, nullable=False)

    recommendations = Column(JSON, nullable=False)

    summary = Column(String, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )