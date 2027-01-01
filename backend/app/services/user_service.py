from fastapi import HTTPException, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import create_access_token
from app.core.rate_limit import login_limiter
from app.core.security import hash_password, verify_password
from app.models.user_model import User
from app.schemas.user_schema import Token, UserCreate, UserLogin

# Checked when the account does not exist, so that response times do not
# reveal which email addresses are registered.
_DUMMY_HASH = hash_password("no-such-user")


async def _ensure_available(user_data: UserCreate, db: AsyncSession):
    result = await db.execute(
        select(User.id).where(func.lower(User.email) == user_data.email).limit(1)
    )
    if result.first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists",
        )

    result = await db.execute(
        select(User.id).where(User.username == user_data.username)
    )
    if result.first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )


async def create_user(user_data: UserCreate, db: AsyncSession):
    await _ensure_available(user_data, db)

    # Hashing is deliberately slow, so keep it off the event loop.
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=await run_in_threadpool(hash_password, user_data.password),
    )
    db.add(new_user)

    try:
        await db.commit()
    except IntegrityError:
        # Someone registered the same details after the check above.
        await db.rollback()
        await _ensure_available(user_data, db)
        raise

    await db.refresh(new_user)
    return new_user


async def login_user(
    user_data: UserLogin,
    db: AsyncSession,
) -> Token:
    email = user_data.email.lower()
    login_limiter.record(email)

    # Older accounts may differ only by capitalisation; prefer an exact match.
    result = await db.execute(
        select(User)
        .where(func.lower(User.email) == email)
        .order_by((User.email == user_data.email).desc(), User.id)
        .limit(1)
    )
    user = result.scalars().first()

    password_matches = await run_in_threadpool(
        verify_password,
        user_data.password,
        user.hashed_password if user else _DUMMY_HASH,
    )

    if not user or not password_matches:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    login_limiter.reset(email)

    return Token(
        access_token=create_access_token(data={"sub": str(user.id)}),
        token_type="bearer",
    )
