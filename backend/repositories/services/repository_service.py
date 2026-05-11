from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import DuplicateRepositoryError, RecordNotFoundError
from backend.repositories.models.repository import Repository
from backend.repositories.schemas.repository import RepositoryMetadata
from backend.repositories.services.github_client import GitHubRepositoryClient


class RepositoryService:
    def __init__(self, session: AsyncSession, github_client: GitHubRepositoryClient) -> None:
        self.session = session
        self.github_client = github_client

    async def exists_by_identifier(self, identifier: str) -> bool:
        result = await self.session.execute(
            select(Repository.id).where(Repository.external_identifier == identifier)
        )
        return result.scalar_one_or_none() is not None

    async def create_repository(self, identifier: str) -> Repository:
        if await self.exists_by_identifier(identifier):
            raise DuplicateRepositoryError(f"Repository '{identifier}' already exists.")

        metadata = await self.github_client.fetch_repository(identifier)
        repository = self._build_repository(identifier, metadata)
        self.session.add(repository)

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise DuplicateRepositoryError(f"Repository '{identifier}' already exists.") from exc

        await self.session.refresh(repository)
        return repository

    async def get_repository(self, repository_id: int) -> Repository:
        repository = await self.session.get(Repository, repository_id)
        if repository is None:
            raise RecordNotFoundError(f"Repository record {repository_id} was not found.")
        return repository

    async def refresh_repository(self, repository_id: int) -> Repository:
        repository = await self.get_repository(repository_id)
        metadata = await self.github_client.fetch_repository(repository.external_identifier)

        repository.github_id = metadata.github_id
        repository.full_name = metadata.full_name
        repository.html_url = metadata.html_url
        repository.description = metadata.description
        repository.stars = metadata.stars
        repository.forks = metadata.forks
        repository.open_issues_count = metadata.open_issues_count
        repository.default_branch = metadata.default_branch
        repository.owner_login = metadata.owner_login
        repository.language = metadata.language
        repository.topics = metadata.topics
        repository.raw_metadata = metadata.raw_metadata

        await self.session.commit()
        await self.session.refresh(repository)
        return repository

    async def delete_repository(self, repository_id: int) -> None:
        repository = await self.get_repository(repository_id)
        await self.session.delete(repository)
        await self.session.commit()

    @staticmethod
    def _build_repository(identifier: str, metadata: RepositoryMetadata) -> Repository:
        return Repository(
            external_identifier=identifier,
            github_id=metadata.github_id,
            full_name=metadata.full_name,
            html_url=metadata.html_url,
            description=metadata.description,
            stars=metadata.stars,
            forks=metadata.forks,
            open_issues_count=metadata.open_issues_count,
            default_branch=metadata.default_branch,
            owner_login=metadata.owner_login,
            language=metadata.language,
            topics=metadata.topics,
            raw_metadata=metadata.raw_metadata,
        )

