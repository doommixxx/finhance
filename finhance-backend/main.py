from fastapi import FastAPI
from app.api.errors import install_errors
from fastapi.middleware.cors import CORSMiddleware
import os
import uvicorn
from contextlib import asynccontextmanager

import asyncio
from contextlib import suppress
from app.api.v1 import transactions, goals, users, auth, expenses
from app.core.database import engine
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker = asyncio.create_task(expenses.deliver_events())
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker
        await engine.dispose()


app = FastAPI(
    title="Finhance API",
    description="API для управления личными финансами",
    version="1.1.0",
    lifespan=lifespan,
)

install_errors(app)
app.include_router(expenses.router, prefix="/api/v1", tags=["expense-requests"])
# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[*settings.ALLOWED_ORIGINS, "http://127.0.0.1:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(
    transactions.router, prefix="/api/v1/transactions", tags=["transactions"]
)
app.include_router(goals.router, prefix="/api/v1/goals", tags=["goals"])


@app.get("/")
async def root():
    return {"message": "Finhance API", "version": app.version}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=int(os.environ.get("BACKEND_PORT", "8000")),
        reload=True,
    )
