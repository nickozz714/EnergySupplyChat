from sqlalchemy import Column, Integer, Text, DateTime
from sqlalchemy.sql import func

from app.core.db import Base


class VoorbeeldVraag(Base):
    __tablename__ = "voorbeeld_vraag"

    id = Column(Integer, primary_key=True)
    vraag = Column(Text, nullable=False)
    voorbeeld_sql = Column(Text, nullable=False)
    aangemaakt_op = Column(DateTime(timezone=True), server_default=func.now())
