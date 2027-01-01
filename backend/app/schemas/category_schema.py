from datetime import datetime
from app.models.enums import CategoryIcon, CategoryColor
from app.schemas.common import Name
from pydantic import BaseModel, ConfigDict


class CategoryCreate(BaseModel):
    name: Name
    icon: CategoryIcon
    color: CategoryColor


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    icon: CategoryIcon
    color: CategoryColor
    created_at: datetime


class CategoryUpdate(BaseModel):
    # Omitted fields are left unchanged; sending null is rejected.
    name: Name = None
    icon: CategoryIcon = None
    color: CategoryColor = None