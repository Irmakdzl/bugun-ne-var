from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.database import Base, engine
from app.routers import auth, events, favorites, my_events, profile

# Import models so tables are registered
from app import models  # noqa: F401

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(favorites.router)
app.include_router(my_events.router)
app.include_router(profile.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}
