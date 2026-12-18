from sqlalchemy import Column,Integer,String,DateTime,Boolean,ForeignKey,func
from app.db.database import Base


class RefreshTokens(Base):
    __tablename__="refresh_tokens"
    id=Column(Integer,primary_key=True,nullable=False)
    user_id=Column(Integer,ForeignKey("users.id"),nullable=False)
    jti=Column(String(36),nullable=False,unique=True)
    expires_at=Column(DateTime(timezone=True),nullable=False)
    is_revoked=Column(Boolean,nullable=False,default=False)
    created_at=Column(DateTime(timezone=True),server_default=func.now())