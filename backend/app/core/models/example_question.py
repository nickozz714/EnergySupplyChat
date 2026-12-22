from sqlalchemy import Column, Integer, Text, DateTime
from sqlalchemy.sql import func

from app.core.db import Base


class ExampleQuestion(Base):
    __tablename__ = "example_question"

    id = Column(Integer, primary_key=True)
    question = Column(Text, nullable=False)
    example_sql = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
