from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_model import User


async def ensure_name_available(
    model,
    name: str,
    current_user: User,
    db: AsyncSession,
    detail: str,
    status_code: int = status.HTTP_409_CONFLICT,
    exclude_id: int | None = None,
):
    """Reject a wallet or category name the user already has, ignoring case.

    The user row stays locked until the transaction ends, so two simultaneous
    requests cannot both pass the check.
    """
    await db.execute(
        select(User.id).where(User.id == current_user.id).with_for_update(key_share=True)
    )

    query = select(model.id).where(
        model.user_id == current_user.id,
        func.lower(model.name) == func.lower(name),
    )
    if exclude_id is not None:
        query = query.where(model.id != exclude_id)

    if (await db.execute(query.limit(1))).first():
        raise HTTPException(status_code=status_code, detail=detail)
