from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, JSON
from src.models.base import Base

class CardModel(Base):
    __tablename__ = 'cards'
    __table_args__ = {'schema': 'kaiten'}
    
    card_id = Column(String, primary_key=True)
    title = Column(String(500), nullable=False)
    board_id = Column(String, ForeignKey('kaiten.boards.board_id'))
    column_id = Column(String, ForeignKey('kaiten.columns.column_id'))
    space_id = Column(String, ForeignKey('kaiten.spaces.space_id'))
    task_type = Column(String(100))
    is_closed = Column(Boolean, default=False)
    assignee_id = Column(String, ForeignKey('kaiten.users.user_id'))
    card_type_id = Column(String)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
    properties = Column(JSON)
    raw_data = Column(JSON)