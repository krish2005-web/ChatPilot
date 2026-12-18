from pydantic import BaseModel


class ChatCreate(BaseModel):
    document_id: int
    title: str = "New Chat"

class ChatMessageCreate(BaseModel):
    content: str