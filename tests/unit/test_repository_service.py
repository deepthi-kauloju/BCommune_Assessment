from unittest.mock import AsyncMock, Mock

import pytest

from backend.repositories.services.repository_service import RepositoryService


@pytest.mark.asyncio
async def test_exists_by_identifier_detects_duplicate() -> None:
    result = Mock()
    result.scalar_one_or_none.return_value = 1
    session = AsyncMock()
    session.execute.return_value = result
    service = RepositoryService(session=session, github_client=AsyncMock())

    exists = await service.exists_by_identifier("encode/httpx")

    assert exists is True


@pytest.mark.asyncio
async def test_exists_by_identifier_returns_false_when_absent() -> None:
    result = Mock()
    result.scalar_one_or_none.return_value = None
    session = AsyncMock()
    session.execute.return_value = result
    service = RepositoryService(session=session, github_client=AsyncMock())

    exists = await service.exists_by_identifier("encode/httpx")

    assert exists is False

