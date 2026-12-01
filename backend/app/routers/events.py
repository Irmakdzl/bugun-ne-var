from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from app.db.database import get_db
from app.models.event import Event
from app.models.favorite import Favorite
from app.models.saved_event import SavedEvent
from app.models.user import User
from app.schemas.event import EventOut, EventListResponse
from app.core.deps import get_current_user_optional
from app.services.ticketmaster_service import search_and_sync_events, _normalize_city

router = APIRouter(prefix="/api/events", tags=["events"])


def annotate_events(db: Session, events: list[Event], user: User | None) -> list[EventOut]:
    fav_ids = set()
    saved_ids = set()
    if user and events:
        event_ids = [e.id for e in events]
        fav_ids = {r[0] for r in db.query(Favorite.event_id).filter(Favorite.user_id == user.id, Favorite.event_id.in_(event_ids)).all()}
        saved_ids = {r[0] for r in db.query(SavedEvent.event_id).filter(SavedEvent.user_id == user.id, SavedEvent.event_id.in_(event_ids)).all()}
    result = []
    for e in events:
        out = EventOut.model_validate(e)
        out.is_favorite = e.id in fav_ids
        out.is_saved = e.id in saved_ids
        result.append(out)
    return result


def apply_filters(query, city: str | None, q: str | None, category: str | None, is_free: bool | None, period: str | None, date_from: date | None, date_to: date | None):
    if city:
        # Normalize Turkish city names (İstanbul/Istanbul etc.) before exact
        # comparison; SQLite's lower() is not locale-aware for Turkish letters.
        query = query.filter(Event.city == _normalize_city(city))
    if q:
        like = f"%{q.lower()}%"
        query = query.filter(or_(func.lower(Event.title).like(like), func.lower(Event.description).like(like), func.lower(Event.category).like(like), func.lower(Event.venue).like(like)))
    if category:
        query = query.filter(func.lower(Event.category) == category.lower())
    if is_free is not None:
        query = query.filter(Event.is_free == is_free)
    today = date.today()
    if period == "today":
        query = query.filter(Event.date == today)
    elif period == "week":
        query = query.filter(Event.date >= today, Event.date <= today + timedelta(days=7))
    elif period == "month":
        query = query.filter(Event.date >= today, Event.date <= today + timedelta(days=30))
    if date_from:
        query = query.filter(Event.date >= date_from)
    if date_to:
        query = query.filter(Event.date <= date_to)
    return query


@router.get("", response_model=EventListResponse)
async def list_events(
    city: str | None = None,
    q: str | None = None,
    category: str | None = None,
    is_free: bool | None = None,
    period: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sort: str = "date_asc",
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    # Sync from external API based on primary search intent. When no city is
    # selected we still seed the DB with the default city, but we don't filter
    # the response by it.
    sync_city = city or "Istanbul"
    _, sync_error = await search_and_sync_events(db, city=sync_city, keyword=q, size=50)

    query = apply_filters(
        db.query(Event),
        city=city,
        q=q,
        category=category,
        is_free=is_free,
        period=period,
        date_from=date_from,
        date_to=date_to,
    )

    if sort == "date_desc":
        query = query.order_by(Event.date.desc().nullslast(), Event.time.desc().nullslast())
    elif sort == "title_asc":
        query = query.order_by(Event.title.asc())
    elif sort == "newest":
        query = query.order_by(Event.created_at.desc())
    else:
        query = query.order_by(Event.date.asc().nullslast(), Event.time.asc().nullslast())

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    if total == 0 and sync_error:
        raise HTTPException(status_code=503, detail=sync_error)

    return EventListResponse(items=annotate_events(db, items, current_user), total=total, page=page, page_size=page_size)


@router.get("/popular", response_model=list[EventOut])
async def popular_events(city: str | None = "Istanbul", db: Session = Depends(get_db), current_user: User | None = Depends(get_current_user_optional)):
    sync_city = _normalize_city(city) or "İstanbul"
    _, err = await search_and_sync_events(db, city=sync_city, size=50)
    q = db.query(Event).filter(Event.city == sync_city)
    q = q.filter(or_(Event.date.is_(None), Event.date >= date.today()))
    items = q.order_by(Event.date.asc().nullslast()).limit(8).all()
    if not items and err:
        raise HTTPException(status_code=503, detail=err)
    return annotate_events(db, items, current_user)


@router.get("/upcoming", response_model=list[EventOut])
async def upcoming_events(city: str | None = "Istanbul", db: Session = Depends(get_db), current_user: User | None = Depends(get_current_user_optional)):
    sync_city = _normalize_city(city) or "İstanbul"
    _, err = await search_and_sync_events(db, city=sync_city, size=50)
    today = date.today()
    items = db.query(Event).filter(Event.city == sync_city, Event.date >= today).order_by(Event.date.asc(), Event.time.asc().nullslast()).limit(8).all()
    if not items and err:
        raise HTTPException(status_code=503, detail=err)
    return annotate_events(db, items, current_user)


@router.get("/categories", response_model=list[str])
def categories(db: Session = Depends(get_db)):
    rows = db.query(Event.category).distinct().order_by(Event.category.asc()).all()
    cats = [r[0] for r in rows if r[0]]
    defaults = ["Konser", "Tiyatro", "Sinema", "Sergi", "Festival", "Atölye", "Spor", "Ücretsiz"]
    for d in defaults:
        if d not in cats:
            cats.append(d)
    return cats


@router.get("/{event_id}", response_model=EventOut)
async def get_event(event_id: int, db: Session = Depends(get_db), current_user: User | None = Depends(get_current_user_optional)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Etkinlik bulunamadı.")
    return annotate_events(db, [event], current_user)[0]
