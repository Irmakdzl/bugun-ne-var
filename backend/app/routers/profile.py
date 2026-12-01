from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from app.db.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.favorite import Favorite
from app.models.saved_event import SavedEvent

router = APIRouter(prefix="/api/profile", tags=["profile"])


class ProfileOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    favorites_count: int
    saved_events_count: int


@router.get("", response_model=ProfileOut)
def get_profile(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    fav_count = db.query(Favorite).filter(Favorite.user_id == current_user.id).count()
    saved_count = db.query(SavedEvent).filter(SavedEvent.user_id == current_user.id).count()
    return ProfileOut(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        favorites_count=fav_count,
        saved_events_count=saved_count,
    )
