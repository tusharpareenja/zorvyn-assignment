from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireRoles, get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import Message, Paginated
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
async def read_me(
    current: Annotated[User, Depends(get_current_user)],
) -> User:
    return current


@router.get("", response_model=Paginated[UserRead])
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(RequireRoles(UserRole.admin))],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> Paginated[UserRead]:
    skip = (page - 1) * page_size
    items, total = await user_service.list_users(db, skip=skip, limit=page_size)
    return Paginated(
        items=[UserRead.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=UserRead, status_code=201)
async def create_user(
    data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(RequireRoles(UserRole.admin))],
) -> User:
    user = await user_service.create_user(db, data)
    await db.commit()
    return user


@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> User:
    if current.role != UserRole.admin and current.id != user_id:
        raise ForbiddenError("You can only access your own profile")
    user = await user_service.get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int,
    data: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> User:
    if current.role != UserRole.admin and current.id != user_id:
        raise ForbiddenError("You can only update your own profile")
    if current.role != UserRole.admin and (
        data.role is not None or data.status is not None
    ):
        raise ForbiddenError("Only admins can change role or status")
    user = await user_service.update_user(db, user_id, data)
    await db.commit()
    return user


@router.delete("/{user_id}", response_model=Message)
async def remove_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(RequireRoles(UserRole.admin))],
) -> Message:
    if user_id == current.id:
        raise ForbiddenError("Cannot delete your own account")
    await user_service.delete_user(db, user_id)
    await db.commit()
    return Message(detail="User deleted")
