from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import Name

# Addresses are compared and stored in lower case so that one person cannot
# end up with two accounts, or fail to log in, because of capitalisation.
Email = Annotated[EmailStr, Field(max_length=120), AfterValidator(str.lower)]


class UserCreate(BaseModel):
    username: Name
    email: Email
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str
