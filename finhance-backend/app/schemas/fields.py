from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, model_validator, Field, StringConstraints

PositiveAmount = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
NonBlank = Annotated[str, StringConstraints(pattern=r"\S")]


def require_value(value):
    """При частичном обновлении поле можно пропустить, но нельзя обнулить."""
    if value is None:
        raise ValueError("Поле не может быть null")
    return value


class Input(BaseModel, extra="forbid"):
    @model_validator(mode="before")
    @classmethod
    def validate_input(cls, data):
        if isinstance(data, dict):
            if not data:
                raise ValueError("Передайте хотя бы одно поле")
            password = data.get("password")
            if isinstance(password, str) and len(password.encode()) > 72:
                raise ValueError("Допустимо до 72 байт пароля")
            for field in ("date", "target_date"):
                if data.get(field) is not None and not isinstance(data[field], str):
                    raise ValueError(f"{field} должно быть строкой даты и времени")
            for name in ("amount", "target_amount"):
                if name in data and type(data[name]) not in (float, int, Decimal):
                    raise ValueError(f"{name} должно быть числом")
        return data
