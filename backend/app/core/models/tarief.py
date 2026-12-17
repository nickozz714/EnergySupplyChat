from sqlalchemy import Column, Integer, Float, DateTime, Enum

from app.core.db import Base
from app.core.models.aansluiting import AansluitingType


class Tarief(Base):
    __tablename__ = "tarief"

    id = Column(Integer, primary_key=True)
    type = Column(Enum(AansluitingType), nullable=False)
    geldig_vanaf = Column(DateTime(timezone=True), nullable=False)
    prijs_per_eenheid = Column(Float, nullable=False)
