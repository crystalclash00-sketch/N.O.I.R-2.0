"""CRUD for user-approved private memories."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import MemoryItem, User
from ..routes.users import get_current_user
from ..schemas import MemoryCreate, MemoryResponse

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.get("", response_model=list[MemoryResponse])
def list_memory(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list(db.scalars(
        select(MemoryItem).where(MemoryItem.user_id == user.id)
        .order_by(MemoryItem.updated_at.desc())
    ).all())


@router.post("", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
def create_memory(payload: MemoryCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = MemoryItem(user_id=user.id, category=payload.category.strip().lower(), content=payload.content.strip())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{memory_id}", response_model=MemoryResponse)
def update_memory(memory_id: int, payload: MemoryCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.scalar(select(MemoryItem).where(MemoryItem.id == memory_id, MemoryItem.user_id == user.id))
    if item is None:
        raise HTTPException(status_code=404, detail="Memory item not found")
    item.category = payload.category.strip().lower()
    item.content = payload.content.strip()
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(memory_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.scalar(select(MemoryItem).where(MemoryItem.id == memory_id, MemoryItem.user_id == user.id))
    if item is None:
        raise HTTPException(status_code=404, detail="Memory item not found")
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
