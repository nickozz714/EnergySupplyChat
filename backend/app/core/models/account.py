from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.core.db import Base


class Account(Base):
    __tablename__ = "account"

    id = Column(Integer, primary_key=True)
    klant_id = Column(Integer, ForeignKey("klant.id"), nullable=False)
    naam = Column(String(255), nullable=False)
    kostenplaats = Column(String(100), nullable=True)
    adres = Column(String(255), nullable=True)

    klant = relationship("Klant", back_populates="accounts")
    contracten = relationship("Contract", back_populates="account", cascade="all, delete-orphan")
