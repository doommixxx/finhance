from pydantic import AwareDatetime
from app.schemas.fields import Input
from app.schemas.fields import require_value, PositiveAmount, NonBlank
from pydantic import field_validator, BaseModel
from typing import Optional
from datetime import datetime
from app.models.goal import GoalStatus


class GoalBase(Input):
    title: NonBlank
    description: Optional[str] = None
    target_amount: PositiveAmount
    target_date: Optional[AwareDatetime] = None


class GoalCreate(GoalBase):
    pass


class GoalUpdate(Input):
    title: Optional[NonBlank] = None
    description: Optional[str] = None
    target_amount: Optional[PositiveAmount] = None
    target_date: Optional[AwareDatetime] = None
    status: Optional[GoalStatus] = None

    @field_validator("status")
    @classmethod
    def editable(cls, v):
        if v == GoalStatus.COMPLETED:
            raise ValueError("Статус completed вычисляет сервер")
        return v

    _require_value = field_validator("title", "target_amount", "status")(require_value)


class GoalInDB(GoalBase):
    target_amount: float
    id: int
    user_id: int
    current_amount: float
    status: GoalStatus
    is_achieved: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class Goal(GoalInDB):
    pass


class GoalProgress(BaseModel):
    goal_id: int
    title: str
    current_amount: float
    target_amount: float
    progress_percentage: float
    days_remaining: Optional[int] = None


class GoalReplace(GoalBase):
    description: str | None
    target_date: AwareDatetime | None


class Contribution(Input):
    amount: PositiveAmount
