from datetime import datetime, date as dt_date, timezone
from sqlalchemy import String, DateTime, Date, Float, Boolean, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("external_id", "source", name="uq_event_external_source"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    external_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="ticketmaster", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), index=True, default="Diğer")
    city: Mapped[str] = mapped_column(String(120), index=True, default="Bilinmiyor")
    venue: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    date: Mapped[dt_date | None] = mapped_column(Date, index=True, nullable=True)
    time: Mapped[str | None] = mapped_column(String(20), nullable=True)
    price: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_free: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    image_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    favorites = relationship("Favorite", back_populates="event", cascade="all, delete-orphan")
    saved_events = relationship("SavedEvent", back_populates="event", cascade="all, delete-orphan")
