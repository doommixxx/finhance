from pydantic import Field
from app.schemas.fields import Input
from app.schemas.fields import require_value, NonBlank
from pydantic import field_validator, BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserBase(Input):
    email: EmailStr
    username: NonBlank


class UserCreate(UserBase):
    password: str = Field(min_length=1)


class UserUpdate(Input):
    email: Optional[EmailStr] = None
    username: Optional[NonBlank] = None
    password: Optional[str] = Field(None, min_length=1)

    _require_value = field_validator("username", "email", "password")(require_value)


class UserInDB(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class User(UserInDB):
    pass


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
