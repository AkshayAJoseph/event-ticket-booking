from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models  # noqa: F401 - ensures SQLAlchemy models are registered
from app.config import get_settings
from app.database import get_db
from app.routes.auth import router as auth_router
from app.routes.bookings import router as bookings_router
from app.routes.events import router as events_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Event Ticket Booking API", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health_check(db: Session = Depends(get_db)):
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}

    app.include_router(auth_router)
    app.include_router(events_router)
    app.include_router(bookings_router)
    return app


app = create_app()