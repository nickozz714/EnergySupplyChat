import enum

from sqlalchemy import Column, Integer, Numeric, String, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.db import Base


class CustomerSector(str, enum.Enum):
    industry = "industry"
    office = "office"
    retail = "retail"
    logistics = "logistics"
    hospitality = "hospitality"
    agriculture = "agriculture"


class Customer(Base):
    __tablename__ = "customer"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    chamber_of_commerce_number = Column(String(20), unique=True, nullable=False)
    address = Column(String(255), nullable=True)
    # Geografische gegevens van het hoofdvestigingsadres, voor plotting op kaart
    # en vragen als "hoeveel klanten per provincie".
    city = Column(String(100), nullable=True)
    province = Column(String(100), nullable=True)
    latitude = Column(Numeric(9, 6), nullable=True)
    longitude = Column(Numeric(9, 6), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Bedrijfssector, bepaalt het verbruiksprofiel.
    sector = Column(Enum(CustomerSector), nullable=False)

    accounts = relationship("Account", back_populates="customer", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="customer", cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="customer", cascade="all, delete-orphan")
