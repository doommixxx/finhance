from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Boolean,
    false,
    Enum,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class GoalStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    target_amount = Column(Numeric(14, 2), nullable=False)
    current_amount = Column(
        Numeric(14, 2), nullable=False, default=0, server_default="0"
    )
    status = Column(
        Enum(GoalStatus),
        nullable=False,
        default=GoalStatus.ACTIVE,
        server_default=GoalStatus.ACTIVE.name,
    )
    target_date = Column(DateTime(timezone=True), nullable=True)
    is_achieved = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        Index("ix_goals_user_created_at", "user_id", "created_at"),
        CheckConstraint("title ~ '[^[:space:]]'", name="ck_goals_title_present"),
        CheckConstraint(
            "target_amount > 0 AND target_amount <> 'NaN'",
            name="ck_goals_target_amount",
        ),
        CheckConstraint(
            "current_amount >= 0 AND current_amount <> 'NaN'",
            name="ck_goals_current_amount",
        ),
    )

    # Relationships
    user = relationship("User", back_populates="goals")
