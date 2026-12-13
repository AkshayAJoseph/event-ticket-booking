from sqlalchemy import select

from app import models  # noqa: F401
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models.user import User, UserRole
from app.security import hash_password


def seed_admin() -> None:
    Base.metadata.create_all(bind=engine)
    settings = get_settings()

    with SessionLocal() as db:
        email = settings.admin_email.strip().lower()
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            print(f"Admin already exists: {email}")
            return

        admin = User(
            name=settings.admin_name,
            email=email,
            password_hash=hash_password(settings.admin_password),
            role=UserRole.ADMIN.value,
        )
        db.add(admin)
        db.commit()
        print(f"Created admin user: {email}")


if __name__ == "__main__":
    seed_admin()