from backend.repositories.services.github_client import map_github_repository_response


def test_maps_github_repository_payload_to_metadata() -> None:
    payload = {
        "id": 42,
        "full_name": "encode/httpx",
        "html_url": "https://github.com/encode/httpx",
        "description": "A next generation HTTP client.",
        "stargazers_count": 12000,
        "forks_count": 900,
        "open_issues_count": 123,
        "default_branch": "master",
        "language": "Python",
        "topics": ["http", "async"],
        "owner": {"login": "encode"},
    }

    metadata = map_github_repository_response(payload)

    assert metadata.github_id == 42
    assert metadata.full_name == "encode/httpx"
    assert metadata.stars == 12000
    assert metadata.owner_login == "encode"
    assert metadata.topics == ["http", "async"]
    assert metadata.raw_metadata == payload

