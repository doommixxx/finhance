import asyncio
import hmac
import logging
import os
from datetime import datetime
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, Field, PositiveInt
from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.api.common import Key, once
from app.core.config import settings
from app.core.database import AsyncSessionLocal, get_db
from app.models.expense import ExpenseEvent as Event, ExpenseRequest as Expense
from app.models.user import User
from app.schemas.fields import Input, NonBlank, PositiveAmount
from app.services.auth_service import get_current_user

router = APIRouter()
Db = Annotated[AsyncSession, Depends(get_db)]
Actor = Annotated[User, Depends(get_current_user)]
Status = Literal["pending", "approved", "rejected"]


class Submission(Input):
    title: str = Field(pattern=r"\S", max_length=120)
    amount: PositiveAmount
    reviewer: NonBlank


class Decision(Input):
    status: Literal["approved", "rejected"]


class Card(BaseModel):
    id: int
    title: str
    amount: float
    status: Status
    author: str
    reviewer: str
    incoming: bool
    created_at: datetime


class Delivery(Input):
    event_id: PositiveInt


class Notice(BaseModel):
    event_id: int
    request_id: int
    status: Status
    title: str


def visible(uid):
    return or_(Expense.author_id == uid, Expense.reviewer_id == uid)


def cards(uid):
    author, reviewer = aliased(User), aliased(User)
    return (
        select(
            Expense.id,
            Expense.title,
            Expense.amount,
            Expense.status,
            author.username.label("author"),
            reviewer.username.label("reviewer"),
            (Expense.reviewer_id == uid).label("incoming"),
            Expense.created_at,
        )
        .join_from(Expense, author, author.id == Expense.author_id)
        .join_from(Expense, reviewer, reviewer.id == Expense.reviewer_id)
        .where(visible(uid))
    )


@router.get("/expense-requests/")
async def list_requests(
    db: Db,
    user: Actor,
    start_date: AwareDatetime | None = None,
    end_date: AwareDatetime | None = None,
) -> list[Card]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(400, "Начало периода позже конца")
    query = cards(user.id)
    if start_date:
        query = query.where(Expense.created_at >= start_date)
    if end_date:
        query = query.where(Expense.created_at <= end_date)
    return [
        Card(**row)
        for row in (await db.execute(query.order_by(Expense.id.desc()))).mappings()
    ]


async def record(db, item, uid):
    await db.flush()
    db.add(Event(request_id=item.id, status=item.status))
    row = (await db.execute(cards(uid).where(Expense.id == item.id))).mappings().one()
    return Card(**row)


@router.post("/expense-requests/", status_code=201)
async def submit(
    request: Request, db: Db, user: Actor, key: Key, data: Submission
) -> Card:
    async def create():
        reviewer = await db.scalar(
            select(User.id).where(User.username == data.reviewer, User.is_active)
        )
        if not reviewer:
            raise HTTPException(404, "Не найден активный пользователь с таким именем")
        if reviewer == user.id:
            raise HTTPException(409, "Выберите другого согласующего")
        item = Expense(
            author_id=user.id,
            reviewer_id=reviewer,
            title=data.title.strip(),
            amount=data.amount,
            status="pending",
        )
        db.add(item)
        return await record(db, item, user.id)

    return await once(db, user.id, request, key, data, create)


@router.post("/expense-requests/{request_id}/decisions", status_code=201)
async def decide(
    request_id: PositiveInt,
    request: Request,
    db: Db,
    user: Actor,
    key: Key,
    data: Decision,
) -> Card:
    async def apply():
        item = await db.scalar(
            select(Expense).where(Expense.id == request_id).with_for_update()
        )
        if not item:
            raise HTTPException(404, "Заявка не найдена")
        if user.id != item.reviewer_id:
            raise HTTPException(
                403, "Решение доступно только назначенному согласующему"
            )
        if item.status != "pending":
            raise HTTPException(409, "Решение уже принято")
        item.status = data.status
        return await record(db, item, user.id)

    return await once(db, user.id, request, key, data, apply)


@router.get("/notifications/")
async def notifications(db: Db, user: Actor) -> list[Notice]:
    query = (
        select(
            Event.id.label("event_id"), Event.request_id, Event.status, Expense.title
        )
        .join(Expense, Expense.id == Event.request_id)
        .where(Event.delivered, visible(user.id))
        .order_by(Event.id.desc())
        .limit(20)
    )
    return [Notice(**row) for row in (await db.execute(query)).mappings()]


def signature(event_id):
    return hmac.digest(
        settings.SECRET_KEY.encode(), f"expense-event:{event_id}".encode(), "sha256"
    ).hex()


@router.post("/webhooks/expenses", status_code=204)
async def receive(db: Db, data: Delivery, x_event_signature: str = Header(default="")):
    if not hmac.compare_digest(
        x_event_signature.encode(), signature(data.event_id).encode()
    ):
        raise HTTPException(401, "Неверная подпись события")
    result = await db.execute(
        update(Event).where(Event.id == data.event_id).values(delivered=True)
    )
    if not result.rowcount:
        raise HTTPException(404, "Событие не найдено")
    await db.commit()


async def deliver_events():
    """Only committed events are visible. Never hold a DB connection during HTTP."""
    port = int(os.environ.get("BACKEND_PORT", "8000"))
    url = f"http://127.0.0.1:{port}/api/v1/webhooks/expenses"
    async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
        while True:
            try:
                async with AsyncSessionLocal() as db:
                    ids = (
                        await db.scalars(
                            select(Event.id)
                            .where(~Event.delivered)
                            .order_by(Event.id)
                            .limit(25)
                        )
                    ).all()
                for event_id in ids:
                    response = await client.post(
                        url,
                        json={"event_id": event_id},
                        headers={"X-Event-Signature": signature(event_id)},
                    )
                    response.raise_for_status()
            except Exception as error:
                logging.warning("Expense delivery deferred (%s)", type(error).__name__)
                await asyncio.sleep(10)
            else:
                await asyncio.sleep(2)
