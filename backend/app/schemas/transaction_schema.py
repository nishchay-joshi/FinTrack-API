from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TransactionType
from app.schemas.common import DbId, Note


class TransactionCreate(BaseModel):
    wallet_id: DbId
    category_id: DbId | None = None
    amount: float = Field(gt=0, allow_inf_nan=False)
    transaction_type: TransactionType
    note: Note = None


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    wallet_id: int
    category_id: int | None
    amount: float
    transaction_type: TransactionType
    note: str | None
    timestamp: datetime


class TransactionUpdate(BaseModel):
    # Omitted fields are left unchanged; only category and note accept null.
    wallet_id: DbId = None
    category_id: DbId | None = None
    amount: float = Field(default=None, gt=0, allow_inf_nan=False)
    transaction_type: TransactionType = None
    note: Note = None


class TransferCreate(BaseModel):
    source_wallet_id: DbId
    destination_wallet_id: DbId
    amount: float = Field(gt=0, allow_inf_nan=False)
    note: Note = None
