import pytest
from pydantic import ValidationError

from backend.repositories.schemas.repository import CreateRepositoryRequest


def test_accepts_owner_repo_identifier() -> None:
    payload = CreateRepositoryRequest(source="tiangolo/fastapi")

    assert payload.source == "tiangolo/fastapi"


def test_accepts_github_repository_url() -> None:
    payload = CreateRepositoryRequest(source="https://github.com/encode/httpx")

    assert payload.source == "encode/httpx"


@pytest.mark.parametrize(
    "source",
    [
        "not-a-repo",
        "https://gitlab.com/encode/httpx",
        "ftp://github.com/encode/httpx",
    ],
)
def test_rejects_invalid_source_values(source: str) -> None:
    with pytest.raises(ValidationError):
        CreateRepositoryRequest(source=source)


def test_rejects_missing_source_field() -> None:
    with pytest.raises(ValidationError):
        CreateRepositoryRequest()

