from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import Settings, get_settings
from backend.core.database import get_db_session
from backend.repositories.schemas.repository import CreateRepositoryRequest, RepositoryResponse
from backend.repositories.services.github_client import GitHubRepositoryClient
from backend.repositories.services.repository_service import RepositoryService

router = APIRouter(prefix="/repositories", tags=["repositories"])


def get_repository_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> RepositoryService:
    return RepositoryService(session=session, github_client=GitHubRepositoryClient(settings))


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def create_repository(
    payload: CreateRepositoryRequest,
    service: RepositoryService = Depends(get_repository_service),
) -> RepositoryResponse:
    return await service.create_repository(payload.source)


@router.get("/{repository_id}", response_model=RepositoryResponse, status_code=status.HTTP_200_OK)
async def get_repository(
    repository_id: int,
    service: RepositoryService = Depends(get_repository_service),
) -> RepositoryResponse:
    return await service.get_repository(repository_id)


@router.put("/{repository_id}", response_model=RepositoryResponse, status_code=status.HTTP_200_OK)
async def refresh_repository(
    repository_id: int,
    service: RepositoryService = Depends(get_repository_service),
) -> RepositoryResponse:
    return await service.refresh_repository(repository_id)


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    repository_id: int,
    service: RepositoryService = Depends(get_repository_service),
) -> Response:
    await service.delete_repository(repository_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

