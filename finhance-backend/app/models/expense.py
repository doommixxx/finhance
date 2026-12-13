from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    false,
    func,
)

from app.core.database import Base


class ExpenseRequest(Base):
    __tablename__ = "expense_requests"

    id = Column(Integer, primary_key=True)
    author_id = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    reviewer_id = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    title = Column(String(120), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    status = Column(String(10), nullable=False)
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    __table_args__ = (
        CheckConstraint("author_id <> reviewer_id"),
        CheckConstraint("amount > 0 AND amount <> 'NaN'"),
        CheckConstraint("status IN ('pending','approved','rejected')"),
    )


class ExpenseEvent(Base):
    __tablename__ = "expense_events"

    id = Column(Integer, primary_key=True)
    request_id = Column(
        Integer, ForeignKey("expense_requests.id", ondelete="CASCADE"), nullable=False
    )
    status = Column(String(10), nullable=False)
    delivered = Column(Boolean, nullable=False, server_default=false())
    __table_args__ = (UniqueConstraint("request_id", "status"),)
