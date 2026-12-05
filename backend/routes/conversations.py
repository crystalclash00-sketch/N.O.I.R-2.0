"""User-scoped conversation history endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Conversation, Message, User, utc_now
from ..routes.users import get_current_user
from ..schemas import ConversationCreate, ConversationResponse, MessageCreate, MessageResponse

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationResponse])
def list_conversations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list(db.scalars(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
    ).all())


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = Conversation(user_id=user.id, title=payload.title.strip() or "New conversation")
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
def list_messages(conversation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = db.scalar(select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    ))
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return list(db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation.id, Message.user_id == user.id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    ).all())


@router.post("/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def add_message(conversation_id: int, payload: MessageCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = db.scalar(select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    ))
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    message = Message(
        conversation_id=conversation.id,
        user_id=user.id,
        role=payload.role,
        content=payload.content,
    )
    db.add(message)
    conversation.updated_at = utc_now()
    db.commit()
    db.refresh(message)
    return message
