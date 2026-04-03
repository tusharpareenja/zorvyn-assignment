"""
Create an initial admin user if none exist (development bootstrap).

Usage (from project root, with DATABASE_URL set):

    python -m scripts.seed_admin
"""

import asyncio
import os
import sys

# Ensure project root is on path when run as script
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings  # noqa: E402
from app.database import AsyncSessionLocal  # noqa: E402
from app.models.enums import UserRole, UserStatus  # noqa: E402
from app.schemas.user import UserCreate  # noqa: E402
from app.services import user_service  # noqa: E402


async def main() -> None:
    email = os.environ.get("SEED_ADMIN_EMAIL", "admin@example.com")
    password = os.environ.get("SEED_ADMIN_PASSWORD", "ChangeMe123!")

    async with AsyncSessionLocal() as db:
        _, total = await user_service.list_users(db, skip=0, limit=1)
        if total > 0:
            print("Users already exist; skipping seed.")
            return

        user = await user_service.create_user(
            db,
            UserCreate(
                email=email,
                full_name="System Admin",
                password=password,
                role=UserRole.admin,
                status=UserStatus.active,
            ),
        )
        await db.commit()
        print(f"Created admin user id={user.id} email={user.email}")


if __name__ == "__main__":
    _ = get_settings()
    asyncio.run(main())
