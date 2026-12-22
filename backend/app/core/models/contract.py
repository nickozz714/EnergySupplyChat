import enum

from sqlalchemy import Column, Integer, String, Date, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db import Base


class ContractStatus(str, enum.Enum):
    active = "active"
    ended = "ended"
    cancelled = "cancelled"


class ContractType(str, enum.Enum):
    fixed = "fixed"
    dynamic = "dynamic"


class Contract(Base):
    __tablename__ = "contract"

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("account.id"), nullable=False)
    contract_number = Column(String(50), unique=True, nullable=False)
    type = Column(Enum(ContractType), default=ContractType.fixed, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    status = Column(Enum(ContractStatus), default=ContractStatus.active, nullable=False)

    account = relationship("Account", back_populates="contracts")
    connections = relationship("Connection", back_populates="contract", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="contract")
