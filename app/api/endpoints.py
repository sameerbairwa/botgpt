from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.schemas.dtos import (
    ConversationCreate, 
    ConversationRead, 
    ChatResponse, 
    ChatRequest,
    MessageRead
)
from app.services.conversation import ConversationService
from app.services.document import DocumentService

router = APIRouter()
conversation_service = ConversationService()
document_service = DocumentService()

@router.post("/conversations", response_model=ConversationRead)
def create_conversation(data: ConversationCreate, db: Session = Depends(get_db)):
    """
    Create a new conversation.
    """
    return conversation_service.create_conversation(db, data)

@router.get("/users/{email}/conversations", response_model=List[ConversationRead])
def get_user_conversations(email: str, db: Session = Depends(get_db)):
    """
    List all conversations for a user.
    """
    # Simple email lookup for demo
    return conversation_service.get_user_conversations(db, email)

@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)):
    """
    Delete a conversation.
    """
    success = conversation_service.delete_conversation(db, conversation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "success"}

@router.get("/conversations/{conversation_id}", response_model=ConversationRead)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    """
    Get conversation history.
    """
    conversation = conversation_service.get_conversation(db, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation

@router.post("/conversations/{conversation_id}/messages", response_model=ChatResponse)
def send_message(conversation_id: int, request: ChatRequest, db: Session = Depends(get_db)):
    """
    Send a message and get an AI response.
    """
    try:
        return conversation_service.process_chat(db, conversation_id, request.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/documents/ingest")
def ingest_document(content: str, source: str = "manual_upload"):
    """
    Ingest text content into the RAG vector store.
    """
    try:
        count = document_service.ingest_text(content, source)
        return {"status": "success", "chunks_added": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
