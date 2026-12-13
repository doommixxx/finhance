from app.api.common import Key, once, check_owner
from app.models.goal import Goal as Record
from fastapi import Request
from pydantic import PositiveInt
from app.schemas.goal import GoalReplace
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.core.database import get_db
from app.models.goal import GoalStatus
from app.schemas.goal import Contribution
from app.schemas.goal import Goal, GoalCreate, GoalUpdate, GoalProgress
from app.schemas.user import User
from app.services.goal_service import GoalService
from app.services.auth_service import get_current_user as require_user

router = APIRouter()


@router.post("/", response_model=Goal, status_code=201)
async def create_goal(
    request: Request,
    key: Key,
    data: GoalCreate,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    return await once(
        db,
        current_user.id,
        request,
        key,
        data,
        lambda: GoalService(db).create_goal(current_user.id, data),
    )


@router.get("/", response_model=List[Goal])
async def get_goals(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status_filter: Optional[GoalStatus] = Query(None),
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Получить список целей пользователя"""
    goal_service = GoalService(db)

    goals = await goal_service.get_user_goals(
        user_id=current_user.id, skip=skip, limit=limit, status_filter=status_filter
    )
    return goals


@router.get("/progress", response_model=List[GoalProgress])
async def get_goals_progress(
    current_user: User = Depends(require_user), db: AsyncSession = Depends(get_db)
):
    """Получить прогресс по всем активным целям"""
    goal_service = GoalService(db)

    progress = await goal_service.get_goals_progress(user_id=current_user.id)
    return progress


@router.get("/{goal_id}", response_model=Goal)
async def get_goal(
    goal_id: PositiveInt,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Получить конкретную цель"""
    await check_owner(db, Record, goal_id, current_user.id)
    goal_service = GoalService(db)

    goal = await goal_service.get_goal(goal_id=goal_id, user_id=current_user.id)
    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Цель не найдена"
        )

    return goal


@router.put("/{goal_id}", response_model=Goal)
async def replace_goal(
    goal_id: PositiveInt,
    goal_update: GoalReplace,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_goal(goal_id, goal_update, current_user, db)


@router.patch("/{goal_id}", response_model=Goal)
async def update_goal(
    goal_id: PositiveInt,
    goal_update: GoalUpdate,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Обновить цель"""
    await check_owner(db, Record, goal_id, current_user.id)
    goal_service = GoalService(db)

    goal = await goal_service.update_goal(
        goal_id=goal_id, user_id=current_user.id, goal_update=goal_update
    )
    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Цель не найдена"
        )

    return goal


@router.post("/{goal_id}/contributions", response_model=Goal, status_code=201)
async def contribute(
    request: Request,
    key: Key,
    goal_id: PositiveInt,
    data: Contribution,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    async def apply():
        await check_owner(db, Record, goal_id, current_user.id)
        service = GoalService(db)
        try:
            success = await service.contribute_to_goal(
                goal_id, current_user.id, data.amount
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if not success:
            raise HTTPException(409, "Пополнять можно только активную цель")
        return await service.get_goal(goal_id, current_user.id)

    return await once(db, current_user.id, request, key, data, apply)


@router.delete("/{goal_id}", status_code=204)
async def delete_goal(
    goal_id: PositiveInt,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Удалить цель"""
    await check_owner(db, Record, goal_id, current_user.id)
    goal_service = GoalService(db)

    success = await goal_service.delete_goal(goal_id=goal_id, user_id=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Цель не найдена"
        )

    return None
