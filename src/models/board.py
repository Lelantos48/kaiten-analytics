from sqlalchemy import Column, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from src.models.base import Base

class BoardModel(Base):
    __tablename__ = 'boards'
    __table_args__ = {'schema': 'kaiten'}
    
    board_id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False)
    space_id = Column(String, ForeignKey('kaiten.spaces.space_id'))
    description = Column(Text)
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())