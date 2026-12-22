import enum

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.db import Base


class Sender(str, enum.Enum):
    user = "user"
    agent = "agent"


class Interaction(Base):
    __tablename__ = "interaction"

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=True)
    session_id = Column(String(100), nullable=False, index=True)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("Customer", back_populates="interactions")
    messages = relationship(
        "InteractionMessage",
        back_populates="interaction",
        cascade="all, delete-orphan",
        order_by="InteractionMessage.timestamp",
    )


class InteractionMessage(Base):
    __tablename__ = "interaction_message"

    id = Column(Integer, primary_key=True)
    interaction_id = Column(Integer, ForeignKey("interaction.id"), nullable=False)
    sender = Column(Enum(Sender), nullable=False)
    text = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    interaction = relationship("Interaction", back_populates="messages")
