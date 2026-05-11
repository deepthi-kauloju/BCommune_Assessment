import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

GITHUB_OWNER_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
GITHUB_ALLOWED_HOSTS = {"github.com", "www.github.com"}


def parse_github_repository_source(value: str) -> str:
    raw_value = value.strip()
    if not raw_value:
        raise ValueError("source must not be empty")

    if "://" in raw_value:
        parsed = urlparse(raw_value)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError("source URL must use http or https")
        if parsed.netloc.lower() not in GITHUB_ALLOWED_HOSTS:
            raise ValueError("source URL must point to github.com")

        path_parts = [part for part in parsed.path.strip("/").split("/") if part]
        if len(path_parts) < 2:
            raise ValueError("source URL must include an owner and repository name")
        raw_value = f"{path_parts[0]}/{path_parts[1]}"

    if not GITHUB_OWNER_REPO_RE.fullmatch(raw_value):
        raise ValueError("source must be a GitHub repository identifier like 'owner/repo' or a GitHub repository URL")

    owner, repo = raw_value.split("/", maxsplit=1)
    return f"{owner}/{repo}"


class CreateRepositoryRequest(BaseModel):
    source: str = Field(..., min_length=3, examples=["https://github.com/tiangolo/fastapi"])

    @field_validator("source")
    @classmethod
    def validate_source(cls, value: str) -> str:
        return parse_github_repository_source(value)


class RepositoryMetadata(BaseModel):
    github_id: int
    full_name: str
    html_url: str
    description: str | None = None
    stars: int
    forks: int
    open_issues_count: int
    default_branch: str
    owner_login: str
    language: str | None = None
    topics: list[str] = Field(default_factory=list)
    raw_metadata: dict[str, Any]


class RepositoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_identifier: str
    github_id: int
    full_name: str
    html_url: str
    description: str | None
    stars: int
    forks: int
    open_issues_count: int
    default_branch: str
    owner_login: str
    language: str | None
    topics: list[str]
    created_at: datetime
    updated_at: datetime

