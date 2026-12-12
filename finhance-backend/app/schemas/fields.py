from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

PositiveAmount = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
NonBlank = Annotated[str, StringConstraints(pattern=r"\S")]


def require_value(value):
    """При частичном обновлении поле можно пропустить, но нельзя обнулить."""
    if value is None:
        raise ValueError("Поле не может быть null")
    return value
