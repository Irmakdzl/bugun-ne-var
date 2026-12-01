from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.event import Event
from app.models.saved_event import SavedEvent
from app.models.favorite import Favorite
from app.schemas.event import EventOut

router = APIRouter(prefix="/api/my-events", tags=["my-events"])


@router.get("", response_model=list[EventOut])
def list_my_events(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = (
        db.query(Event)
        .join(SavedEvent, SavedEvent.event_id == Event.id)
        .filter(SavedEvent.user_id == current_user.id)
        .order_by(SavedEvent.created_at.desc())
        .all()
    )
    out = []
    for e in rows:
        item = EventOut.model_validate(e)
        item.is_saved = True
        item.is_favorite = db.query(Favorite).filter(Favorite.user_id == current_user.id, Favorite.event_id == e.id).first() is not None
        out.append(item)
    return out


@router.post("/{event_id}", response_model=EventOut)
def add_my_event(event_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Etkinlik bulunamadı.")
    existing = db.query(SavedEvent).filter(SavedEvent.user_id == current_user.id, SavedEvent.event_id == event_id).first()
    if not existing:
        db.add(SavedEvent(user_id=current_user.id, event_id=event_id))
        db.commit()
    item = EventOut.model_validate(event)
    item.is_saved = True
    item.is_favorite = db.query(Favorite).filter(Favorite.user_id == current_user.id, Favorite.event_id == event_id).first() is not None
    return item


@router.delete("/{event_id}")
def remove_my_event(event_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    row = db.query(SavedEvent).filter(SavedEvent.user_id == current_user.id, SavedEvent.event_id == event_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Kayıtlı etkinlik bulunamadı.")
    db.delete(row)
    db.commit()
    return {"ok": True}
