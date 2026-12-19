import enum

from sqlalchemy import Column, Integer, Numeric, String, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.db import Base


class KlantSector(str, enum.Enum):
    industrie = "industrie"
    kantoor = "kantoor"
    retail = "retail"
    logistiek = "logistiek"
    horeca = "horeca"
    agrarisch = "agrarisch"


class Klant(Base):
    __tablename__ = "klant"

    id = Column(Integer, primary_key=True)
    naam = Column(String(255), nullable=False)
    kvk_nummer = Column(String(20), unique=True, nullable=False)
    adres = Column(String(255), nullable=True)
    # Geografische gegevens van het hoofdvestigingsadres, voor plotting op kaart
    # en vragen als "hoeveel klanten per provincie".
    plaats = Column(String(100), nullable=True)
    provincie = Column(String(100), nullable=True)
    latitude = Column(Numeric(9, 6), nullable=True)
    longitude = Column(Numeric(9, 6), nullable=True)
    aangemaakt_op = Column(DateTime(timezone=True), server_default=func.now())
    # Bedrijfssector, bepaalt het verbruiksprofiel.
    sector = Column(Enum(KlantSector), nullable=False)

    accounts = relationship("Account", back_populates="klant", cascade="all, delete-orphan")
    facturen = relationship("Factuur", back_populates="klant", cascade="all, delete-orphan")
    contactmomenten = relationship("Contactmoment", back_populates="klant", cascade="all, delete-orphan")
