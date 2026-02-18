from pydantic import BaseModel, EmailStr
from typing import List, Optional, Any, Dict
from datetime import datetime

# Message Schemas
class MessageBase(BaseModel):
    role: str
    content: str

class MessageCreate(MessageBase):
    pass

class MessageRead(MessageBase):
    id: int
    conversation_id: int
    timestamp: datetime

    class Config:
        from_attributes = True

# Conversation Schemas
class ConversationBase(BaseModel):
    mode: str = "open"
    metadata_json: Optional[Dict[str, Any]] = {}

class ConversationCreate(ConversationBase):
    user_email: EmailStr # Identify user by email for simplicity in this demo

class ConversationRead(ConversationBase):
    id: int
    user_id: int
    created_at: datetime
    messages: List[MessageRead] = []

    class Config:
        from_attributes = True

# Chat Request/Response
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    history_summary: Optional[str] = None
