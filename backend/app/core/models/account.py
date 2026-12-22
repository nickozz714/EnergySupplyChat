from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.core.db import Base


class Account(Base):
    __tablename__ = "account"

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customer.id"), nullable=False)
    name = Column(String(255), nullable=False)
    cost_center = Column(String(100), nullable=True)
    address = Column(String(255), nullable=True)

    customer = relationship("Customer", back_populates="accounts")
    contracts = relationship("Contract", back_populates="account", cascade="all, delete-orphan")
