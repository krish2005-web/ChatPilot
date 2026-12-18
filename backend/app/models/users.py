from sqlalchemy import String,Integer,Boolean,Column,DateTime,func
from app.db.database import Base

class User(Base):
    __tablename__="users"

    id=Column(Integer,primary_key=True,index=True)
    name=Column(String(100),nullable=False)
    email=Column(String(255),unique=True,nullable=False)
    password_hash=Column(String(255),nullable=False)
    phone_number=Column(String(20),unique=True)
    role=Column(String(30),nullable=False,default="user")
    is_active=Column(Boolean,nullable=False,default=True)
    is_phone_verified=Column(Boolean,nullable=False,default=False)
    created_at=Column(DateTime,server_default=func.now())