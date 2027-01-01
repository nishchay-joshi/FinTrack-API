from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import TransactionType, TransferDirection
from app.schemas.common import DbId, Money, Note


class TransactionCreate(BaseModel):
    wallet_id: DbId
    category_id: DbId | None = None
    amount: Money
    transaction_type: TransactionType
    note: Note = None


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    wallet_id: int
    category_id: int | None
    amount: float
    transaction_type: TransactionType
    transfer_direction: TransferDirection | None
    note: str | None
    timestamp: datetime


class TransactionUpdate(BaseModel):
    # Omitted fields are left unchanged; only category and note accept null.
    wallet_id: DbId = None
    category_id: DbId | None = None
    amount: Money = None
    transaction_type: TransactionType = None
    note: Note = None


class TransferCreate(BaseModel):
    source_wallet_id: DbId
    destination_wallet_id: DbId
    amount: Money
    note: Note = None
