import uuid
from collections import defaultdict
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category_model import Category
from app.models.enums import TransactionType, TransferDirection
from app.models.transaction_model import Transaction
from app.models.user_model import User
from app.models.wallet_model import Wallet
from app.schemas.transaction_schema import TransactionCreate, TransactionUpdate, TransferCreate


def _balance_effect(
    transaction_type: TransactionType,
    amount: Decimal,
    transfer_direction: str | None = None,
) -> Decimal:
    """How much a transaction adds to (or takes from) its wallet's balance."""
    if transaction_type == TransactionType.INCOME:
        return amount
    if transaction_type == TransactionType.EXPENSE:
        return -amount
    return amount if transfer_direction == TransferDirection.IN else -amount


async def _apply_balance_changes(
    changes: dict[int, Decimal],
    current_user: User,
    db: AsyncSession,
):
    """Add each change to its wallet, refusing to push a balance below zero.

    Wallet rows are locked until the transaction ends so that simultaneous
    requests cannot overwrite each other. They are locked in id order so that
    two requests touching the same wallets cannot deadlock.
    """
    result = await db.execute(
        select(Wallet)
        .where(Wallet.id.in_(changes), Wallet.user_id == current_user.id)
        .order_by(Wallet.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    wallets = result.scalars().all()

    if len(wallets) != len(changes):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    for wallet in wallets:
        change = changes[wallet.id]
        new_balance = wallet.balance + change

        if change < 0 and new_balance < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'Insufficient balance in "{wallet.name}".',
            )

        wallet.balance = new_balance


async def _require_category(
    category_id: int | None,
    current_user: User,
    db: AsyncSession,
):
    if category_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expense transactions require a category.",
        )

    # The shared lock stops the category being deleted before we commit.
    result = await db.execute(
        select(Category.id)
        .where(Category.id == category_id, Category.user_id == current_user.id)
        .with_for_update(read=True, key_share=True)
    )

    if not result.first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )


async def create_transaction(
    transaction_data: TransactionCreate,
    current_user: User,
    db: AsyncSession,
):
    category_id = None

    if transaction_data.transaction_type == TransactionType.TRANSFER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transfers must be created using the transfer endpoint.",
        )

    if transaction_data.transaction_type == TransactionType.EXPENSE:
        category_id = transaction_data.category_id
        await _require_category(category_id, current_user, db)

    effect = _balance_effect(transaction_data.transaction_type, transaction_data.amount)
    await _apply_balance_changes({transaction_data.wallet_id: effect}, current_user, db)

    new_transaction = Transaction(
        user_id=current_user.id,
        wallet_id=transaction_data.wallet_id,
        category_id=category_id,
        amount=transaction_data.amount,
        transaction_type=transaction_data.transaction_type,
        note=transaction_data.note,
    )

    db.add(new_transaction)

    await db.commit()
    await db.refresh(new_transaction)

    return new_transaction


async def get_transactions(current_user: User, db: AsyncSession):
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.timestamp.desc(), Transaction.id.desc())
    )

    return result.scalars().all()


async def update_transaction(
    transaction_id: int,
    transaction_data: TransactionUpdate,
    current_user: User,
    db: AsyncSession,
):
    result = await db.execute(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id,
        ).with_for_update()
    )

    transaction = result.scalars().first()

    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )

    updated_fields = transaction_data.model_dump(exclude_unset=True)

    if not updated_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No data sent",
        )

    if transaction.transaction_type == TransactionType.TRANSFER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transfers cannot be edited. Delete the transfer and create a new one.",
        )

    final_wallet_id = updated_fields.get("wallet_id", transaction.wallet_id)
    final_amount = updated_fields.get("amount", transaction.amount)
    final_type = updated_fields.get("transaction_type", transaction.transaction_type)

    if final_type == TransactionType.TRANSFER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transfers must be created using the transfer endpoint.",
        )

    if final_type == TransactionType.EXPENSE:
        await _require_category(
            updated_fields.get("category_id", transaction.category_id),
            current_user,
            db,
        )
    else:
        updated_fields["category_id"] = None

    # Undo the old effect and apply the new one as a single net change.
    changes = defaultdict(Decimal)
    changes[transaction.wallet_id] -= _balance_effect(
        transaction.transaction_type,
        transaction.amount,
    )
    changes[final_wallet_id] += _balance_effect(final_type, final_amount)
    await _apply_balance_changes(changes, current_user, db)

    for field, value in updated_fields.items():
        setattr(transaction, field, value)

    await db.commit()
    await db.refresh(transaction)

    return transaction


async def delete_transaction(
    transaction_id: int,
    current_user: User,
    db: AsyncSession,
):
    """Delete a transaction and reverse its effect. Transfers go as a pair."""
    result = await db.execute(
        select(Transaction.transfer_group_id).where(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id,
        )
    )
    row = result.first()
    transactions = []

    if row:
        same_entry = (
            Transaction.transfer_group_id == row.transfer_group_id
            if row.transfer_group_id
            else Transaction.id == transaction_id
        )
        result = await db.execute(
            select(Transaction)
            .where(same_entry, Transaction.user_id == current_user.id)
            .order_by(Transaction.id)
            .with_for_update()
        )
        transactions = result.scalars().all()

    if not transactions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )

    changes = defaultdict(Decimal)
    for transaction in transactions:
        changes[transaction.wallet_id] -= _balance_effect(
            transaction.transaction_type,
            transaction.amount,
            transaction.transfer_direction,
        )
    await _apply_balance_changes(changes, current_user, db)

    for transaction in transactions:
        await db.delete(transaction)

    await db.commit()


async def create_transfer(
    transfer_data: TransferCreate,
    current_user: User,
    db: AsyncSession,
):
    if transfer_data.source_wallet_id == transfer_data.destination_wallet_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and destination wallets must be different.",
        )

    await _apply_balance_changes(
        {
            transfer_data.source_wallet_id: -transfer_data.amount,
            transfer_data.destination_wallet_id: transfer_data.amount,
        },
        current_user,
        db,
    )

    transfer_group_id = str(uuid.uuid4())

    transactions = [
        Transaction(
            user_id=current_user.id,
            wallet_id=wallet_id,
            category_id=None,
            amount=transfer_data.amount,
            transaction_type=TransactionType.TRANSFER,
            transfer_group_id=transfer_group_id,
            transfer_direction=direction.value,
            note=transfer_data.note,
        )
        for wallet_id, direction in (
            (transfer_data.source_wallet_id, TransferDirection.OUT),
            (transfer_data.destination_wallet_id, TransferDirection.IN),
        )
    ]

    db.add_all(transactions)
    await db.commit()

    for transaction in transactions:
        await db.refresh(transaction)

    return transactions
