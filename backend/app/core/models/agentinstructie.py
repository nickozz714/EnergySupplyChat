from sqlalchemy import Column, Integer, Text, Boolean, DateTime
from sqlalchemy.sql import func

from app.core.db import Base


class AgentInstructie(Base):
    __tablename__ = "agent_instructie"

    id = Column(Integer, primary_key=True)
    instructie = Column(Text, nullable=False)
    actief = Column(Boolean, default=True, nullable=False)
    aangemaakt_op = Column(DateTime(timezone=True), server_default=func.now())
