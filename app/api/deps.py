from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.services import user_service

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    try:
        user_id = int(decode_token(token))
    except ValueError as e:
        raise UnauthorizedError("Invalid token") from e
    user = await user_service.get_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("User not found")
    return user


class RequireRoles:
    """Dependency class: only listed roles may access the route."""

    def __init__(self, *allowed: UserRole):
        self.allowed = allowed

    async def __call__(
        self,
        current: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current.role not in self.allowed:
            raise ForbiddenError("This action is not allowed for your role")
        return current
