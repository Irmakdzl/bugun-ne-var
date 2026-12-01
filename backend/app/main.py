import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.db.database import Base, engine
from app.routers import auth, events, favorites, my_events, profile

# Import models so tables are registered
from app import models  # noqa: F401

logger = logging.getLogger("uvicorn.error")

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add conservative browser-side headers and prevent caching of private data."""

    PRIVATE_PREFIXES = ("/api/auth", "/api/profile", "/api/favorites", "/api/my-events")

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        if request.url.path.startswith(self.PRIVATE_PREFIXES):
            response.headers["Cache-Control"] = "no-store"
        return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    # Pydantic errors contain the submitted values; never echo them back
    # (a mistyped password would otherwise be exposed in the response).
    fields = sorted({
        str(error.get("loc", [])[-1])
        for error in exc.errors()
        if isinstance(error, dict) and error.get("loc")
    })
    return JSONResponse(status_code=422, content={"detail": "Geçersiz istek verisi.", "fields": fields})


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Sunucuda bir hata oluştu."})


app.add_middleware(SecurityHeadersMiddleware)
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
