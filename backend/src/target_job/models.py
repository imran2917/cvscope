from backend.src.utils.db import Base
from sqlalchemy import Column, String, Boolean, Integer, DateTime, JSON, Text, func, ForeignKey
from sqlalchemy.orm import relationship

class TargetJobSchema(Base):
    __tablename__ = "target_job"

    id = Column(Integer,primary_key = True, index = True)
    role_title = Column(String(150), nullable=False)
    role_description = Column(Text, nullable=False)
    role_skills = Column(JSON,nullable=False, default=list)
    target_job_descriptions = Column(JSON, nullable=False, default=list)
    cv_path = Column(String(500), nullable=True)
    cv_text = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    user_id = Column(Integer,ForeignKey("user_table.id", ondelete="CASCADE"), nullable=False, index= True)



