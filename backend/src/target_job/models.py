
from src.utils.db import Base
from sqlalchemy import Column, String, Integer, DateTime, JSON, Text, func, ForeignKey


class TargetJobModel(Base):
    __tablename__ = "target_job"
    id = Column(Integer, primary_key=True, index=True)
    role_title = Column(String(150), nullable=False)
    seniority_level = Column(String(50), nullable = True)
    role_description = Column(Text, nullable=False)
    role_skills = Column(JSON, nullable=False, default=list)
    target_job_descriptions = Column(JSON, nullable=False, default=list)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    user_id = Column(
        Integer,
        ForeignKey("user_table.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
