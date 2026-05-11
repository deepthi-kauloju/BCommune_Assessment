from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.core.database import Base, get_db_session
from backend.core.exceptions import ExternalAPIError, ExternalAPIUnavailableError, register_exception_handlers
from backend.repositories.controllers.repository_controller import get_repository_service, router
from backend.repositories.schemas.repository import RepositoryMetadata
from backend.repositories.services.repository_service import RepositoryService


def make_metadata(identifier: str, stars: int = 10) -> RepositoryMetadata:
    owner, repo = identifier.split("/", maxsplit=1)
    return RepositoryMetadata(
        github_id=100 + stars,
        full_name=identifier,
        html_url=f"https://github.com/{identifier}",
        description=f"{repo} repository",
        stars=stars,
        forks=2,
        open_issues_count=1,
        default_branch="main",
        owner_login=owner,
        language="Python",
        topics=["api", "test"],
        raw_metadata={"id": 100 + stars, "full_name": identifier},
    )


class FakeGitHubClient:
    def __init__(self) -> None:
        self.stars = 10
        self.mode = "ok"

    async def fetch_repository(self, identifier: str) -> RepositoryMetadata:
        if self.mode == "unavailable":
            raise ExternalAPIUnavailableError("Could not reach the GitHub API.")
        if self.mode == "error":
            raise ExternalAPIError("GitHub API returned status 500.")
        return make_metadata(identifier, self.stars)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[tuple[AsyncClient, FakeGitHubClient], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    fake_client = FakeGitHubClient()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    async def override_service(session: AsyncSession = Depends(override_session)) -> RepositoryService:
        return RepositoryService(session=session, github_client=fake_client)

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_repository_service] = override_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client, fake_client

    await engine.dispose()


@pytest.mark.asyncio
async def test_post_success_returns_201(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client

    response = await async_client.post("/repositories", json={"source": "https://github.com/encode/httpx"})

    assert response.status_code == 201
    body = response.json()
    assert body["external_identifier"] == "encode/httpx"
    assert body["full_name"] == "encode/httpx"


@pytest.mark.asyncio
async def test_post_duplicate_returns_409(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client
    await async_client.post("/repositories", json={"source": "encode/httpx"})

    response = await async_client.post("/repositories", json={"source": "encode/httpx"})

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_post_invalid_input_returns_422(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client

    response = await async_client.post("/repositories", json={"source": "https://gitlab.com/encode/httpx"})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_existing_returns_200(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client
    created = await async_client.post("/repositories", json={"source": "encode/httpx"})

    response = await async_client.get(f"/repositories/{created.json()['id']}")

    assert response.status_code == 200
    assert response.json()["full_name"] == "encode/httpx"


@pytest.mark.asyncio
async def test_get_missing_returns_404(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client

    response = await async_client.get("/repositories/999")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_put_existing_returns_200_with_updated_data(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, fake_client = client
    created = await async_client.post("/repositories", json={"source": "encode/httpx"})
    fake_client.stars = 77

    response = await async_client.put(f"/repositories/{created.json()['id']}")

    assert response.status_code == 200
    assert response.json()["stars"] == 77


@pytest.mark.asyncio
async def test_put_missing_returns_404(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client

    response = await async_client.put("/repositories/999")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_existing_returns_204(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client
    created = await async_client.post("/repositories", json={"source": "encode/httpx"})

    response = await async_client.delete(f"/repositories/{created.json()['id']}")

    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.asyncio
async def test_delete_missing_returns_404(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, _ = client

    response = await async_client.delete("/repositories/999")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_post_external_unavailable_returns_503(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, fake_client = client
    fake_client.mode = "unavailable"

    response = await async_client.post("/repositories", json={"source": "encode/httpx"})

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_post_external_error_returns_502(client: tuple[AsyncClient, FakeGitHubClient]) -> None:
    async_client, fake_client = client
    fake_client.mode = "error"

    response = await async_client.post("/repositories", json={"source": "encode/httpx"})

    assert response.status_code == 502
