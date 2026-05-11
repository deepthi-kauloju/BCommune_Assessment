from typing import Any

import httpx

from backend.core.config import Settings
from backend.core.exceptions import ExternalAPIError, ExternalAPIUnavailableError, ExternalResourceNotFoundError
from backend.repositories.schemas.repository import RepositoryMetadata


def map_github_repository_response(payload: dict[str, Any]) -> RepositoryMetadata:
    owner = payload.get("owner") or {}
    return RepositoryMetadata(
        github_id=payload["id"],
        full_name=payload["full_name"],
        html_url=payload["html_url"],
        description=payload.get("description"),
        stars=payload.get("stargazers_count", 0),
        forks=payload.get("forks_count", 0),
        open_issues_count=payload.get("open_issues_count", 0),
        default_branch=payload["default_branch"],
        owner_login=owner.get("login", ""),
        language=payload.get("language"),
        topics=payload.get("topics") or [],
        raw_metadata=payload,
    )


class GitHubRepositoryClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def fetch_repository(self, identifier: str) -> RepositoryMetadata:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "bcommune-rest-api-assessment",
        }
        if self.settings.github_api_token:
            headers["Authorization"] = f"Bearer {self.settings.github_api_token}"

        url = f"{self.settings.github_api_base_url.rstrip('/')}/repos/{identifier}"
        try:
            async with httpx.AsyncClient(timeout=self.settings.external_api_timeout_seconds) as client:
                response = await client.get(url, headers=headers)
        except (httpx.TimeoutException, httpx.NetworkError, httpx.ConnectError) as exc:
            raise ExternalAPIUnavailableError("Could not reach the GitHub API.") from exc

        if response.status_code == 404:
            raise ExternalResourceNotFoundError(f"GitHub repository '{identifier}' was not found.")
        if response.status_code >= 400:
            raise ExternalAPIError(f"GitHub API returned status {response.status_code}.")

        return map_github_repository_response(response.json())

