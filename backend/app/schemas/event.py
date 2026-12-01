from datetime import date as dt_date
from pydantic import BaseModel, ConfigDict


class EventOut(BaseModel):
    id: int
    external_id: str
    source: str
    title: str
    description: str | None = None
    category: str
    city: str
    venue: str | None = None
    address: str | None = None
    date: dt_date | None = None
    time: str | None = None
    price: str | None = None
    is_free: bool = False
    image_url: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    source_url: str | None = None
    is_favorite: bool = False
    is_saved: bool = False

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    items: list[EventOut]
    total: int
    page: int
    page_size: int
