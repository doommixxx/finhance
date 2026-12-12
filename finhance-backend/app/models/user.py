from sqlalchemy import Column, Integer, String, Boolean, DateTime, CheckConstraint, true
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    username = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default=true())
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("email ~ '[^[:space:]]'", name="ck_users_email_present"),
        CheckConstraint("username ~ '[^[:space:]]'", name="ck_users_username_present"),
        CheckConstraint(
            "hashed_password ~ '[^[:space:]]'", name="ck_users_hash_present"
        ),
    )

    # Relationships
    transactions = relationship(
        "Transaction", back_populates="user", passive_deletes="all"
    )
    goals = relationship("Goal", back_populates="user", passive_deletes="all")
