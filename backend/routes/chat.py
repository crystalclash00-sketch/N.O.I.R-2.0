"""Gemini-backed chat with durable, account-scoped history."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..gemini import generate_reply
from ..models import Conversation, MemoryItem, Message, User, utc_now
from ..routes.users import get_current_user
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.conversation_id is None:
        conversation = Conversation(
            user_id=user.id,
            title=payload.message.strip().replace("\n", " ")[:60] or "New conversation",
        )
        db.add(conversation)
        db.flush()
    else:
        conversation = db.scalar(select(Conversation).where(
            Conversation.id == payload.conversation_id,
            Conversation.user_id == user.id,
        ))
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")

    user_message = Message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="user",
        content=payload.message.strip(),
    )
    db.add(user_message)
    conversation.updated_at = utc_now()
    db.commit()

    history_rows = db.scalars(
        select(Message).where(
            Message.conversation_id == conversation.id,
            Message.user_id == user.id,
        ).order_by(Message.created_at.asc(), Message.id.asc()).limit(20)
    ).all()
    memory_rows = db.scalars(
        select(MemoryItem).where(MemoryItem.user_id == user.id)
        .order_by(MemoryItem.updated_at.desc()).limit(30)
    ).all()

    reply = await generate_reply(
        [{"role": row.role, "content": row.content} for row in history_rows],
        [f"{row.category}: {row.content}" for row in memory_rows],
    )
    assistant_message = Message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="assistant",
        content=reply,
    )
    db.add(assistant_message)
    conversation.updated_at = utc_now()
    db.commit()
    return ChatResponse(conversation_id=conversation.id, reply=reply)
