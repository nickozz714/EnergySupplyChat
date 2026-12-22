import enum

from sqlalchemy import Column, Integer, Numeric, String, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db import Base


class ConnectionType(str, enum.Enum):
    electricity = "electricity"
    gas = "gas"


class Connection(Base):
    __tablename__ = "connection"

    id = Column(Integer, primary_key=True)
    contract_id = Column(Integer, ForeignKey("contract.id"), nullable=False)
    ean_code = Column(String(18), unique=True, nullable=False)
    type = Column(Enum(ConnectionType), nullable=False)
    # Aansluitcapaciteit: kW bij electricity, m3/uur bij gas (eenheid volgt uit `type`).
    capacity = Column(Numeric(10, 2), nullable=True)
    address = Column(String(255), nullable=True)
    # Alleen relevant bij type 'electricity'; bepaalt of er feed_in kan zijn.
    has_solar_panels = Column(Boolean, default=False, nullable=False)
    has_home_battery = Column(Boolean, default=False, nullable=False)

    contract = relationship("Contract", back_populates="connections")
    readings = relationship("Reading", back_populates="connection", cascade="all, delete-orphan")
