import enum

from sqlalchemy import Column, Integer, String, Date, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db import Base


class ContractStatus(str, enum.Enum):
    actief = "actief"
    beeindigd = "beeindigd"
    opgezegd = "opgezegd"


class ContractType(str, enum.Enum):
    vast = "vast"
    dynamisch = "dynamisch"


class Contract(Base):
    __tablename__ = "contract"

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("account.id"), nullable=False)
    contractnummer = Column(String(50), unique=True, nullable=False)
    type = Column(Enum(ContractType), default=ContractType.vast, nullable=False)
    startdatum = Column(Date, nullable=False)
    einddatum = Column(Date, nullable=True)
    status = Column(Enum(ContractStatus), default=ContractStatus.actief, nullable=False)

    account = relationship("Account", back_populates="contracten")
    aansluitingen = relationship("Aansluiting", back_populates="contract", cascade="all, delete-orphan")
    facturen = relationship("Factuur", back_populates="contract")
