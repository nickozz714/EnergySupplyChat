import enum

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.db import Base


class Afzender(str, enum.Enum):
    gebruiker = "gebruiker"
    agent = "agent"


class Contactmoment(Base):
    __tablename__ = "contactmoment"

    id = Column(Integer, primary_key=True)
    klant_id = Column(Integer, ForeignKey("klant.id"), nullable=True)
    sessie_id = Column(String(100), nullable=False, index=True)
    samenvatting = Column(Text, nullable=True)
    aangemaakt_op = Column(DateTime(timezone=True), server_default=func.now())

    klant = relationship("Klant", back_populates="contactmomenten")
    berichten = relationship(
        "ContactmomentBericht",
        back_populates="contactmoment",
        cascade="all, delete-orphan",
        order_by="ContactmomentBericht.tijdstip",
    )


class ContactmomentBericht(Base):
    __tablename__ = "contactmoment_bericht"

    id = Column(Integer, primary_key=True)
    contactmoment_id = Column(Integer, ForeignKey("contactmoment.id"), nullable=False)
    afzender = Column(Enum(Afzender), nullable=False)
    tekst = Column(Text, nullable=False)
    tijdstip = Column(DateTime(timezone=True), server_default=func.now())

    contactmoment = relationship("Contactmoment", back_populates="berichten")
