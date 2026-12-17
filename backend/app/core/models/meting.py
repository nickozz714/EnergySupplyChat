import enum

from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, Enum, String
from sqlalchemy.orm import relationship

from app.core.db import Base


class Granulariteit(str, enum.Enum):
    kwartier = "kwartier"
    uur = "uur"
    maand = "maand"
    jaar = "jaar"


class Meting(Base):
    __tablename__ = "meting"

    id = Column(Integer, primary_key=True)
    aansluiting_id = Column(Integer, ForeignKey("aansluiting.id"), nullable=False)
    tijdstip = Column(DateTime(timezone=True), nullable=False)
    waarde = Column(Float, nullable=False)
    eenheid = Column(String(10), nullable=False, default="kWh")
    granulariteit = Column(Enum(Granulariteit), nullable=False)

    aansluiting = relationship("Aansluiting", back_populates="metingen")
