from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Form
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.user import User, UserCreate, Token
from app.services.auth_service import AuthService, get_current_user as require_user
from app.services.user_service import UserService

router = APIRouter()


@router.post("/register", response_model=User, status_code=201)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Регистрация нового пользователя"""
    auth_service = AuthService(db)
    user_service = UserService(db)

    # Проверяем, существует ли пользователь
    existing_user = await user_service.get_user_by_email(user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже существует",
        )

    # Создаем пользователя
    user = await auth_service.create_user(user_data)
    return user


@router.post("/login", response_model=Token)
async def login(
    username: EmailStr = Form(...),
    password: str = Form(..., min_length=1),
    db: AsyncSession = Depends(get_db),
):
    """Аутентификация пользователя"""
    auth_service = AuthService(db)

    if len(password.encode()) > 72:
        raise HTTPException(422, "Допустимо до 72 байт пароля")
    user = await auth_service.authenticate_user(username, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = auth_service.create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=User)
async def get_current_user(current_user: User = Depends(require_user)):
    """Получить информацию о текущем пользователе"""
    return current_user
