from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InactiveUserError, UnauthorizedError
from app.core.security import create_access_token, verify_password
from app.models.enums import UserStatus
from app.models.user import User


async def authenticate_user(
    db: AsyncSession, email: str, password: str
) -> User:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Incorrect email or password")
    if user.status != UserStatus.active:
        raise InactiveUserError()
    return user


def issue_token_for_user(user: User) -> str:
    return create_access_token(subject=user.id)
