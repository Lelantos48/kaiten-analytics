from sqlalchemy import Column, String, ForeignKey
from src.models.base import Base

class ColumnModel(Base):
    __tablename__ = 'columns'
    __table_args__ = {'schema': 'kaiten'}
    
    column_id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False)
    board_id = Column(String, ForeignKey('kaiten.boards.board_id'))