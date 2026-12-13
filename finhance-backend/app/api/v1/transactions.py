from app.api.common import Key, once, check_owner
from app.models.transaction import Transaction as Record
from fastapi import Request
from pydantic import PositiveInt
from app.schemas.transaction import TransactionReplace
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import AwareDatetime

from app.core.database import get_db
from app.models.transaction import TransactionType, TransactionCategory
from app.schemas.transaction import (
    Transaction,
    TransactionCreate,
    TransactionUpdate,
    TransactionSummary,
)
from app.schemas.user import User
from app.services.transaction_service import TransactionService
from app.services.auth_service import get_current_user as require_user

router = APIRouter()


@router.post("/", response_model=Transaction, status_code=201)
async def create_transaction(
    request: Request,
    key: Key,
    data: TransactionCreate,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    return await once(
        db,
        current_user.id,
        request,
        key,
        data,
        lambda: TransactionService(db).create_transaction(current_user.id, data),
    )


@router.get("/", response_model=List[Transaction])
async def get_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    type_filter: Optional[TransactionType] = Query(None),
    category_filter: Optional[TransactionCategory] = Query(None),
    start_date: Optional[AwareDatetime] = Query(None),
    end_date: Optional[AwareDatetime] = Query(None),
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Получить список транзакций пользователя"""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(400, "Начало периода позже конца")
    transaction_service = TransactionService(db)

    transactions = await transaction_service.get_user_transactions(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        type_filter=type_filter,
        category_filter=category_filter,
        start_date=start_date,
        end_date=end_date,
    )
    return transactions


@router.get("/summary", response_model=TransactionSummary)
async def get_transaction_summary(
    start_date: Optional[AwareDatetime] = Query(None),
    end_date: Optional[AwareDatetime] = Query(None),
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Получить сводку по транзакциям"""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(400, "Начало периода позже конца")
    transaction_service = TransactionService(db)

    summary = await transaction_service.get_transaction_summary(
        user_id=current_user.id, start_date=start_date, end_date=end_date
    )
    return summary


@router.get("/{transaction_id}", response_model=Transaction)
async def get_transaction(
    transaction_id: PositiveInt,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Получить конкретную транзакцию"""
    await check_owner(db, Record, transaction_id, current_user.id)
    transaction_service = TransactionService(db)

    transaction = await transaction_service.get_transaction(
        transaction_id=transaction_id, user_id=current_user.id
    )
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Транзакция не найдена"
        )

    return transaction


@router.put("/{transaction_id}", response_model=Transaction)
async def replace_transaction(
    transaction_id: PositiveInt,
    transaction_update: TransactionReplace,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_transaction(
        transaction_id, transaction_update, current_user, db
    )


@router.patch("/{transaction_id}", response_model=Transaction)
async def update_transaction(
    transaction_id: PositiveInt,
    transaction_update: TransactionUpdate,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Обновить транзакцию"""
    await check_owner(db, Record, transaction_id, current_user.id)
    transaction_service = TransactionService(db)

    transaction = await transaction_service.update_transaction(
        transaction_id=transaction_id,
        user_id=current_user.id,
        transaction_update=transaction_update,
    )
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Транзакция не найдена"
        )

    return transaction


@router.delete("/{transaction_id}", status_code=204)
async def delete_transaction(
    transaction_id: PositiveInt,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Удалить транзакцию"""
    await check_owner(db, Record, transaction_id, current_user.id)
    transaction_service = TransactionService(db)

    success = await transaction_service.delete_transaction(
        transaction_id=transaction_id, user_id=current_user.id
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Транзакция не найдена"
        )

    return None
