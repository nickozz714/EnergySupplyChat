from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.db import Base


class Klant(Base):
    __tablename__ = "klant"

    id = Column(Integer, primary_key=True)
    naam = Column(String(255), nullable=False)
    kvk_nummer = Column(String(20), unique=True, nullable=True)
    adres = Column(String(255), nullable=True)
    aangemaakt_op = Column(DateTime(timezone=True), server_default=func.now())

    accounts = relationship("Account", back_populates="klant", cascade="all, delete-orphan")
    facturen = relationship("Factuur", back_populates="klant", cascade="all, delete-orphan")
    contactmomenten = relationship("Contactmoment", back_populates="klant", cascade="all, delete-orphan")
