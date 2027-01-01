from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import Description, Name


class WalletCreate(BaseModel):
    name: Name
    description: Description = None


class WalletResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    balance: float
    created_at: datetime


class WalletUpdate(BaseModel):
    # Omitting the name leaves it unchanged; sending null is rejected.
    name: Name = None
    description: Description = None
