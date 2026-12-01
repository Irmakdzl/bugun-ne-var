import json
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.models.api_cache import ApiCache


def get_cache(db: Session, key: str):
    now = datetime.now(timezone.utc)
    row = db.query(ApiCache).filter(ApiCache.cache_key == key).first()
    if not row:
        return None
    expires_at = row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        db.delete(row)
        db.commit()
        return None
    try:
        return json.loads(row.payload_json)
    except json.JSONDecodeError:
        db.delete(row)
        db.commit()
        return None


def set_cache(db: Session, key: str, payload, ttl_seconds: int):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=ttl_seconds)
    row = db.query(ApiCache).filter(ApiCache.cache_key == key).first()
    data = json.dumps(payload, ensure_ascii=False)
    if row:
        row.payload_json = data
        row.expires_at = expires_at
        row.created_at = now
    else:
        row = ApiCache(cache_key=key, payload_json=data, expires_at=expires_at, created_at=now)
        db.add(row)
    db.commit()
