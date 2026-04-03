from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import get_password_hash
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


async def get_by_id(db: AsyncSession, user_id: int) -> User | None:
    r = await db.execute(select(User).where(User.id == user_id))
    return r.scalar_one_or_none()


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    r = await db.execute(select(User).where(User.email == email))
    return r.scalar_one_or_none()


async def list_users(db: AsyncSession, skip: int = 0, limit: int = 50) -> tuple[list[User], int]:
    count_r = await db.execute(select(func.count()).select_from(User))
    total = int(count_r.scalar_one())
    r = await db.execute(select(User).order_by(User.id).offset(skip).limit(limit))
    return list(r.scalars().all()), total


async def create_user(db: AsyncSession, data: UserCreate) -> User:
    existing = await get_by_email(db, data.email)
    if existing:
        raise ConflictError("Email already registered")
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=get_password_hash(data.password),
        role=data.role,
        status=data.status,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def update_user(db: AsyncSession, user_id: int, data: UserUpdate) -> User:
    user = await get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    if data.email is not None and data.email != user.email:
        other = await get_by_email(db, data.email)
        if other is not None:
            raise ConflictError("Email already in use")
        user.email = data.email
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.password is not None:
        user.hashed_password = get_password_hash(data.password)
    if data.role is not None:
        user.role = data.role
    if data.status is not None:
        user.status = data.status
    await db.flush()
    await db.refresh(user)
    return user


async def delete_user(db: AsyncSession, user_id: int) -> None:
    user = await get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    await db.execute(delete(User).where(User.id == user_id))
