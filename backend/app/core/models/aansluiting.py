import enum

from sqlalchemy import Column, Integer, Numeric, String, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db import Base


class AansluitingType(str, enum.Enum):
    elektriciteit = "elektriciteit"
    gas = "gas"


class Aansluiting(Base):
    __tablename__ = "aansluiting"

    id = Column(Integer, primary_key=True)
    contract_id = Column(Integer, ForeignKey("contract.id"), nullable=False)
    ean_code = Column(String(18), unique=True, nullable=False)
    type = Column(Enum(AansluitingType), nullable=False)
    # Aansluitcapaciteit: kW bij elektriciteit, m3/uur bij gas (eenheid volgt uit `type`).
    capaciteit = Column(Numeric(10, 2), nullable=True)
    adres = Column(String(255), nullable=True)
    # Alleen relevant bij type 'elektriciteit'; bepaalt of er teruglevering kan zijn.
    heeft_zonnepanelen = Column(Boolean, default=False, nullable=False)
    heeft_thuisbatterij = Column(Boolean, default=False, nullable=False)

    contract = relationship("Contract", back_populates="aansluitingen")
    metingen = relationship("Meting", back_populates="aansluiting", cascade="all, delete-orphan")
