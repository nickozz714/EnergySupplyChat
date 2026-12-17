from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship

from app.core.db import Base


class TabelMetadata(Base):
    __tablename__ = "tabel_metadata"

    id = Column(Integer, primary_key=True)
    tabelnaam = Column(String(100), unique=True, nullable=False)
    doel = Column(Text, nullable=True)

    kolommen = relationship("KolomMetadata", back_populates="tabel", cascade="all, delete-orphan")


class KolomMetadata(Base):
    __tablename__ = "kolom_metadata"

    id = Column(Integer, primary_key=True)
    tabel_metadata_id = Column(Integer, ForeignKey("tabel_metadata.id"), nullable=False)
    kolomnaam = Column(String(100), nullable=False)
    doel = Column(Text, nullable=True)
    relaties = Column(Text, nullable=True)

    tabel = relationship("TabelMetadata", back_populates="kolommen")
