from pydantic import AwareDatetime
from app.schemas.fields import Input
from app.schemas.fields import require_value, PositiveAmount
from pydantic import field_validator, BaseModel
from typing import Optional
from datetime import datetime
from app.models.transaction import TransactionType, TransactionCategory


class TransactionBase(Input):
    amount: PositiveAmount
    type: TransactionType
    category: TransactionCategory
    description: Optional[str] = None
    date: Optional[AwareDatetime] = None


class TransactionCreate(TransactionBase):
    _date = field_validator("date")(require_value)


class TransactionUpdate(Input):
    amount: Optional[PositiveAmount] = None
    type: Optional[TransactionType] = None
    category: Optional[TransactionCategory] = None
    description: Optional[str] = None
    date: Optional[AwareDatetime] = None

    _require_value = field_validator("amount", "type", "category", "date")(
        require_value
    )


class TransactionInDB(TransactionBase):
    amount: float
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class Transaction(TransactionInDB):
    pass


class TransactionSummary(BaseModel):
    total_income: float
    total_expenses: float
    balance: float
    transaction_count: int


class TransactionReplace(TransactionBase):
    description: str | None
    date: AwareDatetime
