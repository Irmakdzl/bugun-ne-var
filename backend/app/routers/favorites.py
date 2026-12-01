from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.event import Event
from app.models.favorite import Favorite
from app.schemas.event import EventOut

router = APIRouter(prefix="/api/favorites", tags=["favorites"])


@router.get("", response_model=list[EventOut])
def list_favorites(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = (
        db.query(Event)
        .join(Favorite, Favorite.event_id == Event.id)
        .filter(Favorite.user_id == current_user.id)
        .order_by(Favorite.created_at.desc())
        .all()
    )
    out = []
    for e in rows:
        item = EventOut.model_validate(e)
        item.is_favorite = True
        # check saved
        from app.models.saved_event import SavedEvent
        item.is_saved = db.query(SavedEvent).filter(SavedEvent.user_id == current_user.id, SavedEvent.event_id == e.id).first() is not None
        out.append(item)
    return out


@router.post("/{event_id}", response_model=EventOut)
def add_favorite(event_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Etkinlik bulunamadı.")
    existing = db.query(Favorite).filter(Favorite.user_id == current_user.id, Favorite.event_id == event_id).first()
    if not existing:
        db.add(Favorite(user_id=current_user.id, event_id=event_id))
        db.commit()
    item = EventOut.model_validate(event)
    item.is_favorite = True
    from app.models.saved_event import SavedEvent
    item.is_saved = db.query(SavedEvent).filter(SavedEvent.user_id == current_user.id, SavedEvent.event_id == event_id).first() is not None
    return item


@router.delete("/{event_id}")
def remove_favorite(event_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    fav = db.query(Favorite).filter(Favorite.user_id == current_user.id, Favorite.event_id == event_id).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Favori bulunamadı.")
    db.delete(fav)
    db.commit()
    return {"ok": True}
