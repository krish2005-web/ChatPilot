from sqlalchemy import Column,String,Integer,DateTime,ForeignKey,func
from app.db.database import Base

class Document(Base):
    __tablename__="documents"

    id=Column(Integer,primary_key=True,index=True)
    user_id=Column(Integer,ForeignKey("users.id"),nullable=False)
    filename=Column(String(255),nullable=False)
    file_path=Column(String(500),nullable=False)
    status=Column(String(30),default="processing",nullable=False)
    created_at=Column(DateTime,server_default=func.now(),nullable=False)