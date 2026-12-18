
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.database import get_db, SessionLocal
from app.core.security import get_current_user

from app.models.users import User
from app.models.documents import Document
from app.models.chats import Chat, ChatMessage

from app.schemas.chats import ChatCreate, ChatMessageCreate

from app.services.retrieval_services import search_hybrid_chunks
from app.services.qa_services import generate_answer_stream
from app.services.reranker_service import rerank_chunks

from app.services.cache_services import (
    get_cached_answer,
    set_cached_answer
)

from app.services.semantic_cache_services import (
    get_semantic_answer,
    save_semantic_answer
)

from app.services.rate_limit_service import enforce_rate_limit


router = APIRouter(prefix="/chats", tags=["Chats"])


                      
def get_user_chat(db: Session, chat_id: int, user_id: int):

    chat = db.query(Chat).filter(
        Chat.id == chat_id,
        Chat.user_id == user_id
    ).first()

    if not chat:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    return chat


             
@router.post("/", status_code=201)
def create_chat(
    data: ChatCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.id == data.document_id,
        Document.user_id == current_user.id,
        Document.status == "completed"
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found or not processed"
        )

    new_chat = Chat(
        user_id=current_user.id,
        document_id=data.document_id,
        title=data.title
    )

    try:
        db.add(new_chat)
        db.commit()
        db.refresh(new_chat)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Chat creation failed"
        )

    return {
        "message": "Chat created successfully",
        "chat_id": new_chat.id,
        "title": new_chat.title,
        "document_id": new_chat.document_id
    }


              
@router.post("/{chat_id}/messages")
def send_message(
    chat_id: int,
    data: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

                             
    chat = get_user_chat(
        db,
        chat_id,
        current_user.id
    )

                                 
    document = db.query(Document).filter(
        Document.id == chat.document_id,
        Document.user_id == current_user.id,
        Document.status == "completed"
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found or not processed"
        )

                         
    enforce_rate_limit(
        user_id=current_user.id,
        action="chat",
        limit=20,
        window_seconds=60
    )

                          
    user_message = ChatMessage(
        chat_id=chat.id,
        role="user",
        content=data.content
    )

    db.add(user_message)
    db.commit()

                          
    try:
        cached_answer = get_cached_answer(
            current_user.id,
            chat.document_id,
            data.content
        )

    except Exception as e:
        print("EXACT CACHE ERROR:", repr(e))
        cached_answer = None

    if cached_answer:

        ai_message = ChatMessage(
            chat_id=chat.id,
            role="assistant",
            content=cached_answer
        )

        db.add(ai_message)
        db.commit()

        return StreamingResponse(
            iter([cached_answer]),
            media_type="text/plain",
            headers={"X-Cache": "EXACT_HIT"}
        )

                             
    try:
        semantic_answer = get_semantic_answer(
            current_user.id,
            chat.document_id,
            data.content
        )

    except Exception as e:
        print("SEMANTIC CACHE ERROR:", repr(e))
        semantic_answer = None

    if semantic_answer:

        ai_message = ChatMessage(
            chat_id=chat.id,
            role="assistant",
            content=semantic_answer
        )

        db.add(ai_message)
        db.commit()

        try:
            set_cached_answer(
                current_user.id,
                chat.document_id,
                data.content,
                semantic_answer
            )

        except Exception as e:
            print("EXACT CACHE SAVE ERROR:", repr(e))

        return StreamingResponse(
            iter([semantic_answer]),
            media_type="text/plain",
            headers={"X-Cache": "SEMANTIC_HIT"}
        )

    print("CACHE MISS")

                                 
    chunks = search_hybrid_chunks(
        db,
        current_user.id,
        chat.document_id,
        data.content
    )

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found"
        )

                      
    chunks = rerank_chunks(data.content, chunks)

                        
    context = ""

    for chunk in chunks:
        context += chunk.content + "\n"

                                                
    chat_id_value = chat.id
    user_id = current_user.id
    document_id = chat.document_id
    question = data.content

                                   
    def generate_response():

        answer = ""

                              
        try:
            for token in generate_answer_stream(question, context):
                answer += token
                yield token

        except Exception as e:
            print("CHAT STREAM ERROR:", repr(e))
            raise

                                          
        stream_db = SessionLocal()

        try:
            ai_message = ChatMessage(
                chat_id=chat_id_value,
                role="assistant",
                content=answer
            )

            stream_db.add(ai_message)
            stream_db.commit()

        except Exception as e:
            stream_db.rollback()
            print("AI MESSAGE SAVE ERROR:", repr(e))
            return

        finally:
            stream_db.close()

                          
        try:
            set_cached_answer(
                user_id,
                document_id,
                question,
                answer
            )

        except Exception as e:
            print("EXACT CACHE SAVE ERROR:", repr(e))

                             
        try:
            save_semantic_answer(
                user_id,
                document_id,
                question,
                answer
            )

        except Exception as e:
            print("SEMANTIC CACHE SAVE ERROR:", repr(e))

    return StreamingResponse(
        generate_response(),
        media_type="text/plain",
        headers={"X-Cache": "MISS"}
    )


                                  
@router.get("/{chat_id}/messages")
def get_chat_history(
    chat_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    chat = get_user_chat(
        db,
        chat_id,
        current_user.id
    )

    total = db.query(ChatMessage).filter(
        ChatMessage.chat_id == chat.id
    ).count()

    messages = db.query(ChatMessage).filter(
        ChatMessage.chat_id == chat.id
    ).order_by(
        ChatMessage.id.asc()
    ).offset(skip).limit(limit).all()

    return {
        "chat_id": chat.id,
        "title": chat.title,
        "total": total,
        "skip": skip,
        "limit": limit,
        "messages": [
            {
                "id": message.id,
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at
            }
            for message in messages
        ]
    }


                                    
@router.get("/")
def get_all_chats(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    total = db.query(Chat).filter(
        Chat.user_id == current_user.id
    ).count()

    chats = db.query(Chat).filter(
        Chat.user_id == current_user.id
    ).order_by(
        Chat.created_at.desc(),
        Chat.id.desc()
    ).offset(skip).limit(limit).all()

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "chats": [
            {
                "chat_id": chat.id,
                "title": chat.title,
                "document_id": chat.document_id,
                "created_at": chat.created_at
            }
            for chat in chats
        ]
    }


             
@router.delete("/{chat_id}")
def delete_chat(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    chat = get_user_chat(
        db,
        chat_id,
        current_user.id
    )

    db.query(ChatMessage).filter(
        ChatMessage.chat_id == chat.id
    ).delete(synchronize_session=False)

    db.delete(chat)

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Chat deletion failed"
        )

    return {
        "message": "Chat deleted successfully"
    }
