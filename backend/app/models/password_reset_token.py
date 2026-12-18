from sqlalchemy import Column,Integer,String,DateTime,ForeignKey,func
from app.db.database import Base

class PasswordResetToken(Base):
    __tablename__="password_reset"

    id=Column(Integer,primary_key=True,index=True)
    user_id=Column(Integer,ForeignKey("users.id"),nullable=False)
    token_hash=Column(String(64),nullable=False,unique=True)
    expires_at=Column(DateTime(timezone=True),nullable=False)
    used_at=Column(DateTime(timezone=True),nullable=True)
    created_at=Column(DateTime(timezone=True),server_default=func.now(),nullable=False)
    attempts = Column(Integer, nullable=False, default=0)