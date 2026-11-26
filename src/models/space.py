from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.sql import func
from src.models.base import Base

class SpaceModel(Base):
    __tablename__ = 'spaces'
    __table_args__ = {'schema': 'kaiten'}
    
    space_id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())