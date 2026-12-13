from app.schemas.user import UserBase
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.schemas.user import User, UserUpdate
from app.services.user_service import UserService
from app.services.auth_service import get_current_user as require_user

router = APIRouter()


@router.get("/me", response_model=User)
async def get_current_user(
    current_user: User = Depends(require_user), db: AsyncSession = Depends(get_db)
):
    """Получить информацию о текущем пользователе"""
    return current_user


@router.put("/me", response_model=User)
async def replace_current_user(
    user_update: UserBase,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_current_user(user_update, current_user, db)


@router.patch("/me", response_model=User)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Обновить информацию о текущем пользователе"""
    user_service = UserService(db)

    updated_user = await user_service.update_user(current_user.id, user_update)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )

    return updated_user


@router.delete("/me", status_code=204)
async def delete_current_user(
    current_user: User = Depends(require_user), db: AsyncSession = Depends(get_db)
):
    """Удалить текущего пользователя"""
    user_service = UserService(db)

    try:
        success = await user_service.delete_user(current_user.id)
    except IntegrityError as exc:
        await db.rollback()
        # PostgreSQL distinguishes RESTRICT from a regular FK violation.
        if getattr(exc.orig, "sqlstate", None) not in {"23001", "23503"}:
            raise
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="У пользователя есть операции, цели или заявки",
        ) from exc
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )

    return None
