# GitHub Repository Metadata API

## Project Overview

This service stores metadata for public GitHub repositories in a local PostgreSQL database. I chose the GitHub REST API because it is stable, public, has clear resource URLs, and returns structured repository metadata without requiring an API token for basic usage.

## Architecture Summary

The project uses a layered FastAPI structure: controllers define the REST interface, schemas validate input and output, services handle business logic plus external API calls, and models define the database table. For a `POST /repositories` request, FastAPI validates the request body with Pydantic, the service checks for duplicates, the GitHub client fetches metadata asynchronously, and SQLAlchemy persists the normalized record.

## Prerequisites

- Python 3.10 or newer
- PostgreSQL 13 or newer
- pip
- Optional: Docker and Docker Compose

## Setup Instructions

### Option A: Docker setup

This is the fastest way for a reviewer to run the project because it starts both the API and PostgreSQL.

```bash
git clone <your-repository-url>
cd Bcommune_assessment
copy .env.example .env
docker compose up --build
```

The API will be available at `http://localhost:8000`, and OpenAPI docs will be available at `http://localhost:8000/docs`.

### Option B: Local Python setup

```bash
git clone <your-repository-url>
cd Bcommune_assessment
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m backend.init_db
uvicorn backend.main:app --reload
```

Create the PostgreSQL database before running `backend.init_db`:

```sql
CREATE DATABASE github_metadata;
```

The API runs at `http://localhost:8000`. OpenAPI docs are available at `http://localhost:8000/docs`.

### Quick manual verification

After the server starts, create a repository record:

```bash
curl -X POST http://localhost:8000/repositories ^
  -H "Content-Type: application/json" ^
  -d "{\"source\":\"https://github.com/tiangolo/fastapi\"}"
```

Then read it back:

```bash
curl http://localhost:8000/repositories/1
```

Submitting the same repository again should return `409 Conflict`, and submitting a non-GitHub URL should return `422 Unprocessable Entity`.

## Environment Variables Reference

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `APP_NAME` | No | `GitHub Repository Metadata API` | FastAPI application title. |
| `ENVIRONMENT` | No | `development` | Runtime environment label. |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://postgres:postgres@localhost:5432/github_metadata` | Async SQLAlchemy database connection string. |
| `GITHUB_API_BASE_URL` | No | `https://api.github.com` | Base URL for the GitHub REST API. |
| `GITHUB_API_TOKEN` | No | empty | Optional token to raise GitHub rate limits. Never commit a real token. |
| `EXTERNAL_API_TIMEOUT_SECONDS` | No | `10` | Timeout for GitHub API requests. |

## API Reference

### POST `/repositories`

Request:

```json
{
  "source": "https://github.com/tiangolo/fastapi"
}
```

`source` may be `owner/repo` or a `github.com` repository URL.

Responses:

- `201 Created`

```json
{
  "id": 1,
  "external_identifier": "tiangolo/fastapi",
  "github_id": 160919119,
  "full_name": "tiangolo/fastapi",
  "html_url": "https://github.com/tiangolo/fastapi",
  "description": "FastAPI framework, high performance...",
  "stars": 80000,
  "forks": 7000,
  "open_issues_count": 300,
  "default_branch": "master",
  "owner_login": "tiangolo",
  "language": "Python",
  "topics": ["api", "fastapi"],
  "created_at": "2026-05-11T09:30:00Z",
  "updated_at": "2026-05-11T09:30:00Z"
}
```

- `409 Conflict`: duplicate repository.
- `422 Unprocessable Entity`: missing field, wrong format, unsupported domain.
- `404 Not Found`: GitHub reports that the repository does not exist.
- `502 Bad Gateway`: GitHub returns another 4xx or 5xx error.
- `503 Service Unavailable`: GitHub cannot be reached or times out.

### GET `/repositories/{id}`

Responses:

- `200 OK`: returns the stored repository record.
- `404 Not Found`

```json
{
  "detail": "Repository record 999 was not found."
}
```

This endpoint reads only from the local database.

### PUT `/repositories/{id}`

Responses:

- `200 OK`: returns the updated stored record after re-fetching GitHub metadata.
- `404 Not Found`: local record does not exist, or GitHub says the external repository no longer exists.
- `502 Bad Gateway`: GitHub returns another 4xx or 5xx error.
- `503 Service Unavailable`: GitHub cannot be reached or times out.

### DELETE `/repositories/{id}`

Responses:

- `204 No Content`: record deleted, empty body.
- `404 Not Found`: local record does not exist.

## Running The Tests

Run all tests with:

```bash
pytest
```

The unit tests cover schema validation, GitHub response mapping, and duplicate detection logic with mocked I/O. The integration tests use an async HTTP client, an in-memory SQLite database, and a fake GitHub client to cover all required endpoint scenarios plus `502` and `503` external API failures.

## Design Decisions

- GitHub repositories are identified by normalized `owner/repo` strings, which makes duplicate detection clear while still accepting user-friendly URLs.
- Uniqueness is enforced in PostgreSQL with constraints on `external_identifier` and `github_id`; the service also checks first so callers get a clean `409`.
- `httpx.AsyncClient` is used for external calls because it supports async I/O and timeout configuration directly.
- The project uses SQLAlchemy async ORM with `Base.metadata.create_all` as a simple initialization script instead of Alembic to keep local setup quick for an assessment.
- Tests use SQLite in memory for integration speed, while production configuration remains PostgreSQL as required.

## Assumptions

- The evaluated resource path is `/repositories`; no list endpoint was added because the assessment requires exactly four CRUD endpoints.
- GitHub repository URLs with extra path segments, such as `/owner/repo/issues`, normalize to `/owner/repo`.
- A missing or empty `GITHUB_API_TOKEN` is valid; GitHub’s unauthenticated rate limit applies.
- The optional `frontend/` folder is included because requested, but the assessment itself is backend-only.

## Troubleshooting

- `asyncpg.exceptions.InvalidCatalogNameError`: create the `github_metadata` database or update `DATABASE_URL`.
- `ModuleNotFoundError`: activate the virtual environment and run `pip install -r requirements.txt`.
- `422 Unprocessable Entity` on create: use `owner/repo` or a `https://github.com/owner/repo` URL, not GitLab, Bitbucket, or arbitrary text.
- `503 Service Unavailable`: check network access, DNS, GitHub availability, or lower/raise `EXTERNAL_API_TIMEOUT_SECONDS`.
- GitHub rate limit errors may appear as `502`; set `GITHUB_API_TOKEN` in `.env` to use a higher authenticated limit.

## Frontend

An optional static test client is available at `frontend/index.html`. It expects the API to be running at `http://localhost:8000`.
