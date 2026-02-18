from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.sql import Conversation, Message, User
from app.schemas.dtos import ConversationCreate, ChatResponse
from app.llm.engine import llm_engine
from app.rag.vector import vector_service
from app.utils.logger import setup_logger

logger = setup_logger("conversation_service")

class ConversationService:
    def create_conversation(self, db: Session, conversation_in: ConversationCreate):
        # Check if user exists, else create (simple logic for demo)
        user = db.query(User).filter(User.email == conversation_in.user_email).first()
        if not user:
            user = User(email=conversation_in.user_email)
            db.add(user)
            db.commit()
            db.refresh(user)
        
        db_conversation = Conversation(
            user_id=user.id,
            mode=conversation_in.mode,
            metadata_json=conversation_in.metadata_json
        )
        db.add(db_conversation)
        db.commit()
        db.refresh(db_conversation)
        return db_conversation

    def get_conversation(self, db: Session, conversation_id: int):
        return db.query(Conversation).filter(Conversation.id == conversation_id).first()

    def get_user_conversations(self, db: Session, user_email: str):
        # Join explicitly with User, ensuring only one join path
        # return db.query(Conversation).join(User).filter(User.email == user_email).order_by(Conversation.id.desc()).all()
        # Fallback to explicit lookup (safer)
        user = db.query(User).filter(User.email == user_email).first()
        if not user:
            return []
        return db.query(Conversation).filter(Conversation.user_id == user.id).order_by(Conversation.id.desc()).all()

    def add_message(self, db: Session, conversation_id: int, role: str, content: str):
        msg = Message(conversation_id=conversation_id, role=role, content=content)
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    def delete_conversation(self, db: Session, conversation_id: int) -> bool:
        conversation = self.get_conversation(db, conversation_id)
        if not conversation:
            return False
        db.delete(conversation)
        db.commit()
        return True

    def process_chat(self, db: Session, conversation_id: int, user_message: str) -> ChatResponse:
        # 1. Retrieve Conversation
        conversation = self.get_conversation(db, conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # 2. Add User Message to DB
        self.add_message(db, conversation_id, "user", user_message)

        # 3. Retrieve History
        # We fetch all messages to pass to the context manager.
        # Ideally, we should fetch only necessary ones, but for the "Sliding Window" logic
        # which acts on the *application level* in this design, we fetch and let python handle it.
        # Optimizations: Limit DB query to last N if history is huge.
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.timestamp.asc()).all()
        
        # Exclude the message we just added (the last one) to form "history"
        # The LLM engine expects (history_before, current_input)
        history_dicts = [
            {"role": m.role, "content": m.content} 
            for m in messages[:-1] # Exclude current user message
        ]

        # 4. RAG Retrieval (if applicable)
        context_chunks = None
        if conversation.mode == "rag":
            logger.info(f"RAG mode enabled. Querying vector store for: {user_message}")
            context_chunks = vector_service.query(user_message)

        # 5. Generate Response
        llm_result = llm_engine.generate_response(
            message=user_message,
            history=history_dicts,
            context_chunks=context_chunks
        )
        
        assistant_content = llm_result["response"]
        summary = llm_result["summary"]

        # 6. Save Assistant Response
        self.add_message(db, conversation_id, "assistant", assistant_content)

        # 7. Update Summary in Metadata if generated?
        # The logic requires "generating a summary to pass as context".
        # We did that in the engine. We can optionally store it.
        if summary:
            # Update metadata with latest summary
            meta = conversation.metadata_json or {}
            meta['last_summary'] = summary
            conversation.metadata_json = meta
            db.commit()

        return ChatResponse(
            response=assistant_content,
            history_summary=summary
        )

conversation_service = ConversationService()
