from sqlalchemy import Column, Integer, Text, Boolean, DateTime
from sqlalchemy.sql import func

from app.core.db import Base


class AgentInstruction(Base):
    __tablename__ = "agent_instruction"

    id = Column(Integer, primary_key=True)
    instruction = Column(Text, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
