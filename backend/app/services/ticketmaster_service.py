import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
import httpx
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.event import Event
from app.services.cache_service import get_cache, set_cache

logger = logging.getLogger(__name__)

CATEGORY_MAP = {
    "Music": "Konser",
    "Arts & Theatre": "Tiyatro",
    "Film": "Sinema",
    "Miscellaneous": "Festival",
    "Sports": "Spor",
}

CITY_MAP = {
    "istanbul": "İstanbul",
    "izmir": "İzmir",
    "ankara": "Ankara",
    "eskisehir": "Eskişehir",
    "eskişehir": "Eskişehir",
    "antalya": "Antalya",
    "bursa": "Bursa",
}

# Map fallback only. These are well-known city centres used when the upstream
# event payload has no venue coordinates; they are not fabricated event data.
CITY_CENTERS = {
    "istanbul": (41.0082, 28.9784),
    "ankara": (39.9334, 32.8597),
    "izmir": (38.4237, 27.1428),
    "eskişehir": (39.7767, 30.5206),
    "eskisehir": (39.7767, 30.5206),
    "antalya": (36.9082, 30.6956),
    "bursa": (40.1954, 29.0608),
    "adana": (37.0000, 35.3213),
    "konya": (37.8746, 32.4932),
    "kayseri": (38.7312, 35.4787),
    "samsun": (41.2928, 36.3313),
    "trabzon": (41.0027, 39.7168),
    "denizli": (37.7765, 29.0864),
    "muğla": (37.2153, 28.3636),
    "mugla": (37.2153, 28.3636),
}

TR_CITY_KEYS = set(CITY_CENTERS)


def _normalize_city(city: str | None) -> str | None:
    if not city:
        return None
    c = city.strip()
    return CITY_MAP.get(c.lower(), c)


def _pick_image(images: list[dict]) -> str | None:
    if not images:
        return None
    # prefer 16_9 with reasonable width
    preferred = sorted(images, key=lambda x: (0 if x.get("ratio") == "16_9" else 1, -(x.get("width") or 0)))
    return preferred[0].get("url")


def _pick_category(classifications: list[dict]) -> str:
    if not classifications:
        return "Diğer"
    c = classifications[0]
    segment = (c.get("segment") or {}).get("name")
    genre = (c.get("genre") or {}).get("name")
    if segment in CATEGORY_MAP:
        mapped = CATEGORY_MAP[segment]
        # refine arts/theatre
        if segment == "Arts & Theatre" and genre:
            g = genre.lower()
            if "theatre" in g or "tiyatro" in g:
                return "Tiyatro"
            if "art" in g or "museum" in g or "exhibit" in g:
                return "Sergi"
        if segment == "Miscellaneous" and genre:
            g = genre.lower()
            if "workshop" in g:
                return "Atölye"
        return mapped
    return segment or "Diğer"


def _pick_price(event: dict, title: str = "", description: str = "") -> tuple[str | None, bool]:
    price_ranges = event.get("priceRanges") or []
    if not price_ranges:
        # Ticketmaster often omits priceRanges entirely. Only claim "free" when
        # the source text explicitly says so; otherwise report it as unknown.
        text = f"{title} {description} {event.get('pleaseNote') or ''}".lower()
        free_markers = ("ücretsiz", "free admission", "free entry", "free event", "no admission fee")
        if any(marker in text for marker in free_markers):
            return "Ücretsiz", True
        return "Fiyat bilgisi yok", False
    pr = price_ranges[0]
    min_p = pr.get("min")
    max_p = pr.get("max")
    currency = pr.get("currency", "")
    if min_p == 0 and (max_p == 0 or max_p is None):
        return "Ücretsiz", True
    if min_p is not None and max_p is not None:
        if min_p == max_p:
            return f"{min_p:g} {currency}".strip(), min_p == 0
        return f"{min_p:g} - {max_p:g} {currency}".strip(), False
    if min_p is not None:
        return f"{min_p:g} {currency}+".strip(), min_p == 0
    return "Fiyat bilgisi yok", False


def _normalize_event(raw: dict, fallback_city: str | None = None) -> dict | None:
    external_id = raw.get("id")
    if not external_id:
        return None
    name = raw.get("name") or "İsimsiz Etkinlik"
    dates = (raw.get("dates") or {}).get("start") or {}
    local_date = dates.get("localDate")
    local_time = dates.get("localTime")
    event_date = None
    if local_date:
        try:
            event_date = datetime.strptime(local_date, "%Y-%m-%d").date()
        except ValueError:
            event_date = None

    venues = ((raw.get("_embedded") or {}).get("venues") or [])
    venue = venues[0] if venues else {}
    city = ((venue.get("city") or {}).get("name")) or fallback_city or "Bilinmiyor"
    city = _normalize_city(city) or city
    address_parts = []
    line1 = (venue.get("address") or {}).get("line1")
    if line1:
        address_parts.append(line1)
    vname = venue.get("name")
    location = venue.get("location") or {}
    lat = location.get("latitude")
    lon = location.get("longitude")
    try:
        lat = float(lat) if lat is not None else None
        lon = float(lon) if lon is not None else None
    except (TypeError, ValueError):
        lat, lon = None, None
    if lat is None or lon is None:
        center = CITY_CENTERS.get(city.lower().strip())
        if center:
            lat, lon = center
            address = (", ".join(address_parts) if address_parts else vname or city)
            address = f"{address} (şehir merkezi)"
            address_parts = [address]

    description = raw.get("info") or raw.get("pleaseNote") or raw.get("description")
    if isinstance(description, dict):
        description = str(description)
    if description and len(description) > 2000:
        description = description[:1997] + "..."

    price, is_free = _pick_price(raw, title=name, description=description or "")
    category = _pick_category(raw.get("classifications") or [])

    return {
        "external_id": external_id,
        "source": "ticketmaster",
        "title": name,
        "description": description,
        "category": category,
        "city": city,
        "venue": vname,
        "address": ", ".join(address_parts) if address_parts else vname,
        "date": event_date,
        "time": local_time[:5] if local_time else None,
        "price": price,
        "is_free": is_free,
        "image_url": _pick_image(raw.get("images") or []),
        "latitude": lat,
        "longitude": lon,
        "source_url": raw.get("url"),
    }


def upsert_events(db: Session, normalized_events: list[dict]) -> list[Event]:
    results = []
    for data in normalized_events:
        event = db.query(Event).filter(
            Event.external_id == data["external_id"],
            Event.source == data["source"],
        ).first()
        if event:
            for k, v in data.items():
                setattr(event, k, v)
        else:
            event = Event(**data)
            db.add(event)
        results.append(event)
    db.commit()
    for e in results:
        db.refresh(e)
    return results


async def fetch_ticketmaster_events(city: str | None = None, keyword: str | None = None, size: int = 50) -> dict:
    if not settings.ticketmaster_api_key:
        return {"events": [], "error": "TICKETMASTER_API_KEY yapılandırılmamış. .env dosyasına ücretsiz Ticketmaster API anahtarınızı ekleyin."}

    params: dict[str, Any] = {
        "apikey": settings.ticketmaster_api_key,
        "size": min(size, 100),
        "sort": "date,asc",
    }
    if city:
        params["city"] = city
    if keyword:
        params["keyword"] = keyword
    # Prefer Turkey for known Turkish cities; Ticketmaster may still return results
    if city and city.lower().strip() in TR_CITY_KEYS:
        params["countryCode"] = "TR"

    cache_key = "tm:" + hashlib.sha256(str(sorted(params.items())).encode()).hexdigest()
    # cache is checked by caller with db; this function just fetches
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(f"{settings.ticketmaster_base_url}/events.json", params=params)
            if resp.status_code == 429:
                return {"events": [], "error": "Etkinlik kaynağı rate limitine ulaştı. Lütfen biraz sonra tekrar deneyin."}
            if resp.status_code >= 400:
                logger.warning("Ticketmaster error %s: %s", resp.status_code, resp.text[:300])
                return {"events": [], "error": "Etkinlik kaynağından veri alınamadı."}
            data = resp.json()
    except httpx.RequestError as e:
        logger.exception("Ticketmaster request failed: %s", e)
        return {"events": [], "error": "Etkinlik kaynağına bağlanılamadı."}

    raw_events = ((data.get("_embedded") or {}).get("events") or [])
    normalized = []
    for raw in raw_events:
        n = _normalize_event(raw, fallback_city=city)
        if n:
            normalized.append(n)
    return {"events": normalized, "error": None, "cache_key": cache_key}


async def search_and_sync_events(db: Session, city: str | None = None, keyword: str | None = None, size: int = 50) -> tuple[list[Event], str | None]:
    city_n = _normalize_city(city)
    key_fp = hashlib.sha256(settings.ticketmaster_api_key.encode("utf-8")).hexdigest()[:8]
    cache_key = "tmq:" + key_fp + ":" + hashlib.sha256(f"{city_n}|{keyword}|{size}".lower().encode()).hexdigest()
    cached = get_cache(db, cache_key)
    if cached is not None:
        # return events from DB matching cached external IDs
        ids = cached.get("ids", [])
        if ids:
            events = db.query(Event).filter(Event.id.in_(ids)).all()
            # preserve order
            by_id = {e.id: e for e in events}
            ordered = [by_id[i] for i in ids if i in by_id]
            return ordered, cached.get("error")
        return [], cached.get("error")

    result = await fetch_ticketmaster_events(city=city_n, keyword=keyword, size=size)
    error = result.get("error")
    normalized = result.get("events", [])
    events = upsert_events(db, normalized) if normalized else []
    set_cache(db, cache_key, {"ids": [e.id for e in events], "error": error}, settings.events_cache_ttl_seconds)
    return events, error
