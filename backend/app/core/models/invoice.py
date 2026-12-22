import enum

from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db import Base


class InvoiceStatus(str, enum.Enum):
    open = "open"
    paid = "paid"
    overdue = "overdue"


class Invoice(Base):
    __tablename__ = "invoice"

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=False)
    contract_id = Column(Integer, ForeignKey("contract.id"), nullable=True)
    invoice_number = Column(String(50), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    period_from = Column(Date, nullable=False)
    period_to = Column(Date, nullable=False)
    date = Column(Date, nullable=False)
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.open, nullable=False)

    customer = relationship("Customer", back_populates="invoices")
    contract = relationship("Contract", back_populates="invoices")
