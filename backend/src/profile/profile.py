
from src.utils.db import Base
from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, ForeignKey, func


class ProfileModel(Base):

    __tablename__ = "profile"

    id = Column(Integer, primary_key=True, index=True)

    cv_path = Column(String(500), nullable=True)

    cv_text = Column(Text, nullable=True)

    skills = Column(JSON, nullable=False, default=list)

    professional_description = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("user_table.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )
