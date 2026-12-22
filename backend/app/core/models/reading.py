import enum

from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, Enum, String
from sqlalchemy.orm import relationship

from app.core.db import Base


class ReadingGranularity(str, enum.Enum):
    quarter_hour = "quarter_hour"
    hour = "hour"
    month = "month"
    year = "year"


class ReadingDirection(str, enum.Enum):
    consumption = "consumption"
    feed_in = "feed_in"


class Reading(Base):
    __tablename__ = "reading"

    id = Column(Integer, primary_key=True)
    connection_id = Column(Integer, ForeignKey("connection.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(10), nullable=False, default="kWh")
    granularity = Column(Enum(ReadingGranularity), nullable=False)
    # 'consumption' (afname) of 'feed_in' (opwek die wordt teruggeleverd aan het net).
    direction = Column(Enum(ReadingDirection), default=ReadingDirection.consumption, nullable=False)
    # Het tarief dat op het meettijdstip gold, zodat kosten/vergoeding te berekenen zijn.
    # Alleen gevuld bij quarter_hour-granulariteit (tarief wisselt per kwartier bij dynamische contracten).
    tariff_id = Column(Integer, ForeignKey("tariff.id"), nullable=True)

    connection = relationship("Connection", back_populates="readings")
    tariff = relationship("Tariff")
