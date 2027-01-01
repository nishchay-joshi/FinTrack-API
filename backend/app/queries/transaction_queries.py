from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TransactionType, AnalyticsRange
from app.models.transaction_model import Transaction
from app.models.user_model import User
from app.schemas.responses.analytics import LargestExpense, LargestIncome, MostActiveDay, IncomeExpenseBucket


async def get_total_income(current_user: User, db: AsyncSession):
    result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.INCOME,
        )
    )

    return result.scalar_one()


async def get_total_expense(current_user: User, db: AsyncSession):
    result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.EXPENSE,
        )
    )

    return result.scalar_one()


async def get_transaction_count(current_user: User, db: AsyncSession):
    result = await db.execute(
        select(func.count(Transaction.id)
        ).where(Transaction.user_id == current_user.id)
    )

    return result.scalar_one()


async def get_recent_transactions(
    current_user: User,
    db: AsyncSession,
    limit: int = 5,
):
    result = await db.execute(
        select(Transaction).where(
            Transaction.user_id == current_user.id,
        ).order_by(
            Transaction.timestamp.desc(),
            Transaction.id.desc(),
        ).limit(limit)
    )

    return result.scalars().all()


async def get_savings_rate(
    current_user: User,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    result = await db.execute(select(
            func.coalesce(func.sum(Transaction.amount), 0)
        ).where(
            Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.INCOME,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        )
    )

    total_income = result.scalar_one()

    result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)
        ).where(Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        )
    )

    total_expense = result.scalar_one()

    if total_income == 0:
        return 0

    savings = total_income - total_expense

    return round((savings / total_income) * 100, 2)


async def get_average_daily_spend(
    current_user: User,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)
        ).where(Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        )
    )

    total_expense = result.scalar_one()

    total_days = (end_date.date() - start_date.date()).days + 1

    if total_days <= 0:
        return 0

    return round(total_expense / total_days, 2)


async def get_largest_expense(
    current_user: User,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        ).order_by(Transaction.amount.desc()).limit(1)
    )

    transaction = result.scalars().first()

    if not transaction:
        return LargestExpense(amount=0, note=None)

    return LargestExpense(
        amount=transaction.amount,
        note=transaction.note,
    )


async def get_largest_income(
    current_user: User,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.INCOME,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        ).order_by(Transaction.amount.desc()
        ).limit(1)
    )

    transaction = result.scalars().first()

    if not transaction:
        return LargestIncome(
            largest_income=0,
            largest_income_note=None,
        )

    return LargestIncome(
        largest_income=transaction.amount,
        largest_income_note=transaction.note,
    )


async def get_expense_transaction_count(
    current_user: User,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    result = await db.execute(
        select(func.count(Transaction.id)
        ).where(Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        )
    )

    return result.scalar_one()


async def get_most_active_spending_day(
    current_user: User,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    local_time = func.timezone(str(start_date.tzinfo), Transaction.timestamp)
    result = await db.execute(
        select(
            func.date(local_time).label("day"),
            func.count(Transaction.id).label("count"),
        ).where(Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        ).group_by("day"
        ).order_by(func.count(Transaction.id).desc()
        ).limit(1)
    )

    row = result.first()

    if not row:
        return MostActiveDay(
            day="None",
            transaction_count=0,
        )

    return MostActiveDay(
        day=str(row.day),
        transaction_count=row.count,
    )


async def get_income_vs_expense(
    current_user: User,
    analytics_range: AnalyticsRange,
    start_date: datetime,
    end_date: datetime,
    db: AsyncSession,
):
    """Income and expense per day for 7 days, otherwise in four equal periods.

    Days follow the timezone carried by start_date and end_date.
    """
    result = await db.execute(
        select(
            Transaction.timestamp,
            Transaction.transaction_type,
            Transaction.amount,
        ).where(
            Transaction.user_id == current_user.id,
            Transaction.transaction_type != TransactionType.TRANSFER,
            Transaction.timestamp >= start_date,
            Transaction.timestamp <= end_date,
        )
    )
    transactions = result.all()

    daily = analytics_range == AnalyticsRange.LAST_7_DAYS
    first_day = start_date.date()
    total_days = (end_date.date() - first_day).days + 1
    bucket_count = total_days if daily else 4
    bucket_size, remainder = divmod(total_days, bucket_count)

    buckets = []
    bucket_start = first_day

    for index in range(bucket_count):
        length = bucket_size + (1 if index < remainder else 0)
        bucket_end = bucket_start + timedelta(days=length - 1)
        totals = {TransactionType.INCOME: Decimal(0), TransactionType.EXPENSE: Decimal(0)}

        for transaction in transactions:
            day = transaction.timestamp.astimezone(start_date.tzinfo).date()
            if bucket_start <= day <= bucket_end:
                totals[transaction.transaction_type] += transaction.amount

        label = (
            bucket_start.strftime("%a")
            if daily
            else f"{bucket_start.strftime('%d %b')} - {bucket_end.strftime('%d %b')}"
        )
        buckets.append(
            IncomeExpenseBucket(
                label=label,
                income=totals[TransactionType.INCOME],
                expense=totals[TransactionType.EXPENSE],
            )
        )
        bucket_start = bucket_end + timedelta(days=1)

    return buckets
