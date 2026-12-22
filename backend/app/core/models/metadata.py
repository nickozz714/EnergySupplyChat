from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship

from app.core.db import Base


class TableMetadata(Base):
    __tablename__ = "table_metadata"

    id = Column(Integer, primary_key=True)
    table_name = Column(String(100), unique=True, nullable=False)
    purpose = Column(Text, nullable=True)

    columns = relationship("ColumnMetadata", back_populates="table", cascade="all, delete-orphan")


class ColumnMetadata(Base):
    __tablename__ = "column_metadata"

    id = Column(Integer, primary_key=True)
    table_metadata_id = Column(Integer, ForeignKey("table_metadata.id"), nullable=False)
    column_name = Column(String(100), nullable=False)
    purpose = Column(Text, nullable=True)
    relations = Column(Text, nullable=True)

    table = relationship("TableMetadata", back_populates="columns")
