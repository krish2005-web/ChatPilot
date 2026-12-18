from sqlalchemy import Column,Integer,String,Text,DateTime,ForeignKey,func
from pgvector.sqlalchemy import Vector
from app.db.database import Base

class DocumentChunk(Base):
    __tablename__="document_chunks"

    id=Column(Integer,primary_key=True,index=True)
    document_id=Column(Integer,ForeignKey("documents.id"),nullable=False)
    chunk_index=Column(Integer,nullable=False)
    content=Column(Text,nullable=False)
    page_number=Column(Integer,nullable=False)
    embedding=Column(Vector(384),nullable=False)
    created_at=Column(DateTime,server_default=func.now(),nullable=False)
