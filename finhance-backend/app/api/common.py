import hashlib
from typing import Annotated
from fastapi import Header, HTTPException, Request
from sqlalchemy import text, select
from pydantic import PositiveInt

Key = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)]


async def check_owner(db, model, resource_id: PositiveInt, user_id: int):
    owner = await db.scalar(select(model.user_id).where(model.id == resource_id))
    if owner is None:
        raise HTTPException(404, "Запись не найдена")
    if owner != user_id:
        raise HTTPException(403, "Запись принадлежит другому пользователю")


async def once(db, user_id: int, request: Request, key: str, data, action):
    """Serialize concurrent retries until both the change and response commit."""
    params = {"user_id": user_id, "path": request.url.path, "key": key}
    fingerprint = hashlib.sha256(data.model_dump_json().encode()).hexdigest()
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))"),
        {"scope": f"{user_id}:{params['path']}:{key}"},
    )
    previous = (
        await db.execute(
            text("""
        SELECT fingerprint,response FROM api_requests
        WHERE user_id=:user_id AND path=:path AND key=:key
    """),
            params,
        )
    ).first()
    if previous:
        if previous.fingerprint != fingerprint:
            raise HTTPException(409, "Ключ уже использован с другим телом запроса")
        return previous.response
    result = await action()
    await db.execute(
        text("""
        INSERT INTO api_requests(user_id,path,key,fingerprint,response)
        VALUES (:user_id,:path,:key,:fingerprint,CAST(:response AS json))
    """),
        dict(params, fingerprint=fingerprint, response=result.model_dump_json()),
    )
    await db.commit()
    return result
