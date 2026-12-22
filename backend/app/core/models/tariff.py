import enum

from sqlalchemy import Column, Integer, Float, DateTime, Enum

from app.core.db import Base
from app.core.models.connection import ConnectionType


class TariffDirection(str, enum.Enum):
    supply = "supply"
    feed_in = "feed_in"


class Tariff(Base):
    __tablename__ = "tariff"

    id = Column(Integer, primary_key=True)
    type = Column(Enum(ConnectionType), nullable=False)
    # 'supply' = kale leveringsprijs (consumption), 'feed_in' = vergoeding voor
    # teruggeleverde stroom (alleen bij electricity); meestal aanzienlijk lager.
    direction = Column(Enum(TariffDirection), default=TariffDirection.supply, nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=False)
    price_per_unit = Column(Float, nullable=False)
