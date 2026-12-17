from backend.src.utils.db import Base
from sqlalchemy import Column, String, Boolean, Integer

class UserModel(Base):
    __tablename__ = "user_table"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    username = Column(String, nullable = False)
    email = Column(String)
    hash_password = Column(String, nullable=False)