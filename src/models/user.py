from sqlalchemy import Column, String
from src.models.base import Base

class UserModel(Base):
    __tablename__ = 'users'
    __table_args__ = {'schema': 'kaiten'}
    
    user_id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255))