from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    message = "Unexpected application error."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.message
        super().__init__(self.message)


class RecordNotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    message = "Repository record was not found."


class ExternalResourceNotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    message = "GitHub repository was not found."


class DuplicateRepositoryError(AppError):
    status_code = status.HTTP_409_CONFLICT
    message = "Repository already exists in the database."


class ExternalAPIError(AppError):
    status_code = status.HTTP_502_BAD_GATEWAY
    message = "GitHub API returned an error."


class ExternalAPIUnavailableError(AppError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    message = "GitHub API is unavailable."


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

