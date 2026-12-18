
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException,
    Query
)
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import get_current_user

from app.models.users import User
from app.models.documents import Document
from app.models.documents_chunk import DocumentChunk

from app.services.rate_limit_service import enforce_rate_limit

from app.services.pdf_services import (
    extract_pdf_text,
    split_pdf_text,
    generate_embeddings,
    save_chunks
)

from app.services.qa_services import (
    generate_pdf_summary_stream,
    generate_answer_stream
)

from app.services.retrieval_services import (
    search_hybrid_chunks,
    search_similar_chunks
)

from app.services.reranker_service import rerank_chunks

from app.models.chats import Chat, ChatMessage

from app.services.cache_services import delete_document_cache

from app.services.semantic_cache_services import (
    delete_semantic_document_cache
)

router = APIRouter(prefix="/documents", tags=["Documents"])


class SearchRequest(BaseModel):
    question: str


class AskRequest(BaseModel):
    question: str


BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BASE_DIR / "uploads" / "documents"

MAX_FILE_SIZE = 10 * 1024 * 1024


                          
def get_user_document(db: Session, document_id: int, user_id: int):

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == user_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return document


            
@router.post("/upload", status_code=201)
def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

                                          
    enforce_rate_limit(
        user_id=current_user.id,
        action="pdf_upload",
        limit=5,
        window_seconds=3600
    )

                            
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files allowed"
        )

                            
    header = file.file.read(5)
    file.file.seek(0)

    if header != b"%PDF-":
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

                             
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    unique_filename = f"{uuid4().hex}.pdf"
    file_path = UPLOAD_DIR / unique_filename

    total_size = 0

                      
    try:
        with open(file_path, "wb") as f:

            while True:
                chunk = file.file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size must be below 10 MB"
                    )

                f.write(chunk)

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception:
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="File saving failed"
        )

    finally:
        file.file.close()

                                  
    new_document = Document(
        user_id=current_user.id,
        filename=Path(file.filename).name,
        file_path=str(file_path.relative_to(BASE_DIR)),
        status="processing"
    )

    try:
        db.add(new_document)
        db.commit()
        db.refresh(new_document)

    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Document database error"
        )

                    
    try:
        documents = extract_pdf_text(str(file_path))

        if not documents:
            raise ValueError("No pages found in PDF")

        chunks = split_pdf_text(documents)

        if not chunks:
            raise ValueError("No text found in PDF")

        embeddings = generate_embeddings(chunks)

        total_chunks = save_chunks(
            db,
            new_document.id,
            chunks,
            embeddings
        )

                                       
        new_document.status = "completed"
        db.commit()

        return {
            "message": "PDF processed successfully",
            "document_id": new_document.id,
            "filename": new_document.filename,
            "total_pages": len(documents),
            "total_chunks": total_chunks,
            "status": new_document.status
        }

    except Exception as e:
        db.rollback()

        print("PDF PROCESSING ERROR:", repr(e))

        failed_document = db.query(Document).filter(
            Document.id == new_document.id
        ).first()

        if failed_document:
            failed_document.status = "failed"
            db.commit()

        raise HTTPException(
            status_code=500,
            detail="PDF uploaded but processing failed"
        )


            
@router.post("/{document_id}/search")
def search_document(
    document_id: int,
    data: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

                                 
    document = get_user_document(
        db,
        document_id,
        current_user.id
    )

    if document.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Document is not processed"
        )

                                                 
    enforce_rate_limit(
        user_id=current_user.id,
        action="document_search",
        limit=30,
        window_seconds=60
    )

                             
    results = search_similar_chunks(
        db,
        current_user.id,
        document_id,
        data.question
    )

                      
    results = rerank_chunks(data.question, results)

                       
    return {
        "question": data.question,
        "total_results": len(results),
        "results": [
            {
                "chunk_id": chunk.id,
                "page_number": chunk.page_number,
                "content": chunk.content
            }
            for chunk in results
        ]
    }


                        
@router.post("/{document_id}/ask")
def ask_document(
    document_id: int,
    data: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

                                 
    document = get_user_document(
        db,
        document_id,
        current_user.id
    )

    if document.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Document not processed"
        )

                                                  
    enforce_rate_limit(
        user_id=current_user.id,
        action="document_ask",
        limit=20,
        window_seconds=60
    )

                             
    chunks = search_hybrid_chunks(
        db,
        current_user.id,
        document_id,
        data.question
    )

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found"
        )

                      
    chunks = rerank_chunks(data.question, chunks)

                                
    context = ""

    for chunk in chunks:
        context += f"\nPage {chunk.page_number}:\n"
        context += chunk.content + "\n"

                                  
    return StreamingResponse(
        generate_answer_stream(data.question, context),
        media_type="text/plain"
    )


               
@router.post("/{document_id}/summary")
def summarize_pdf(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

                                 
    document = get_user_document(
        db,
        document_id,
        current_user.id
    )

    if document.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="PDF not processed"
        )

                                               
    enforce_rate_limit(
        user_id=current_user.id,
        action="pdf_summary",
        limit=5,
        window_seconds=3600
    )

                       
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).order_by(
        DocumentChunk.chunk_index
    ).all()

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No PDF content found"
        )

                                   
    return StreamingResponse(
        generate_pdf_summary_stream(chunks),
        media_type="text/plain"
    )



    
                                 
@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

                                 
    document = get_user_document(
        db,
        document_id,
        current_user.id
    )

                            
    file_path = (BASE_DIR / document.file_path).resolve()

    try:
        file_path.relative_to(UPLOAD_DIR.resolve())
    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Invalid document file path"
        )

                                        
    try:
        delete_document_cache(
            current_user.id,
            document_id
        )

        delete_semantic_document_cache(
            current_user.id,
            document_id
        )

    except Exception as e:
        print("CACHE CLEANUP ERROR:", repr(e))

        raise HTTPException(
            status_code=503,
            detail="Cache cleanup failed. Please try again."
        )

                                           
    chat_ids = [
        row[0]
        for row in db.query(Chat.id).filter(
            Chat.document_id == document_id,
            Chat.user_id == current_user.id
        ).all()
    ]

    try:

                                 
        if chat_ids:
            db.query(ChatMessage).filter(
                ChatMessage.chat_id.in_(chat_ids)
            ).delete(synchronize_session=False)

                             
            db.query(Chat).filter(
                Chat.id.in_(chat_ids),
                Chat.user_id == current_user.id
            ).delete(synchronize_session=False)

                              
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete(synchronize_session=False)

                                   
        db.delete(document)

        db.commit()

    except Exception as e:
        db.rollback()

        print("DOCUMENT DELETE ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Document deletion failed"
        )

                               
    try:
        file_path.unlink(missing_ok=True)

    except OSError as e:
        print("PDF FILE DELETE ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Database deleted, but PDF file cleanup failed"
        )

    return {
        "message": "Document and related data deleted successfully",
        "document_id": document_id,
        "deleted_chats": len(chat_ids)
    }



                                    
@router.get("/")
def get_my_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    total = db.query(Document).filter(
        Document.user_id == current_user.id
    ).count()

    documents = db.query(Document).filter(
        Document.user_id == current_user.id
    ).order_by(
        Document.created_at.desc()
    ).offset(skip).limit(limit).all()

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "documents": [
            {
                "id": document.id,
                "filename": document.filename,
                "status": document.status,
                "created_at": document.created_at
            }
            for document in documents
        ]
    }
