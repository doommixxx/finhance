from http import HTTPStatus
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, DataError
from starlette.exceptions import HTTPException


def problem(code, detail, headers=None):
    return JSONResponse(
        {
            "type": "about:blank",
            "title": "Unprocessable Content"
            if code == 422
            else HTTPStatus(code).phrase,
            "status": code,
            "detail": detail,
        },
        status_code=code,
        headers=headers,
        media_type="application/problem+json",
    )


def install_errors(app):
    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return problem(exc.status_code, str(exc.detail), exc.headers)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        error = exc.errors()[0]
        field = ".".join(map(str, error["loc"]))
        return problem(
            400 if error["type"] == "json_invalid" else 422, f"{field}: {error['msg']}"
        )

    @app.exception_handler(IntegrityError)
    async def conflict(request, exc):
        if getattr(exc.orig, "sqlstate", None) in ("23505", "23503", "23001"):
            return problem(409, "Конфликт уникальности или связанных записей")
        return problem(422, "Нарушены ограничения данных")

    @app.exception_handler(DataError)
    async def invalid_value(request, exc):
        return problem(422, "Недопустимое значение поля")

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        return problem(500, "Внутренняя ошибка сервера")
