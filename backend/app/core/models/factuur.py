import enum

from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db import Base


class FactuurStatus(str, enum.Enum):
    open = "open"
    betaald = "betaald"
    te_laat = "te_laat"


class Factuur(Base):
    __tablename__ = "factuur"

    id = Column(Integer, primary_key=True)
    klant_id = Column(Integer, ForeignKey("klant.id"), nullable=False)
    contract_id = Column(Integer, ForeignKey("contract.id"), nullable=True)
    factuurnummer = Column(String(50), unique=True, nullable=False)
    bedrag = Column(Float, nullable=False)
    periode_van = Column(Date, nullable=False)
    periode_tot = Column(Date, nullable=False)
    datum = Column(Date, nullable=False)
    status = Column(Enum(FactuurStatus), default=FactuurStatus.open, nullable=False)

    klant = relationship("Klant", back_populates="facturen")
    contract = relationship("Contract", back_populates="facturen")
