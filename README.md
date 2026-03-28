# CodeReview AI

**AI-Powered Code Review Platform** -- Automated pull request reviews using LLMs with configurable rulesets, inline comments, and an analytics dashboard.

[![CI](https://github.com/DeanKrotzer1111/codereview-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/DeanKrotzer1111/codereview-ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-blue.svg)](https://www.typescriptlang.org)

---

## Architecture

```
+------------------+       +-------------------+       +------------------+
|                  |       |                   |       |                  |
|   GitHub         | ----> |   CodeReview AI   | ----> |   LLM Provider   |
|   (Webhooks)     |       |   (FastAPI)       |       |   (Anthropic /   |
|                  | <---- |                   | <---- |    OpenAI)       |
+------------------+       +-------------------+       +------------------+
                                  |     |
                            +-----+     +-----+
                            |                 |
                    +-------v----+    +-------v-------+
                    |            |    |               |
                    | PostgreSQL |    |  React/Vite   |
                    | (SQLite)   |    |  Dashboard    |
                    |            |    |               |
                    +------------+    +---------------+
```

### Request Flow

```
GitHub PR Event
      |
      v
  Webhook Endpoint (/api/webhooks/github)
      |
      v
  Signature Verification
      |
      v
  Webhook Handler (route by event type)
      |
      v
  Review Service
      |
      +---> Fetch PR diff from GitHub API
      |
      +---> Parse unified diff into structured data
      |
      +---> Format diff for LLM consumption
      |
      +---> Send to LLM (Anthropic Claude / OpenAI GPT)
      |
      +---> Parse structured JSON review response
      |
      +---> Save review + comments to database
      |
      +---> Post inline comments back to GitHub PR
      |
      v
  Review Complete
```

## Features

- **Automated PR Reviews** -- Receives GitHub webhooks, analyzes diffs with LLMs, and posts inline review comments directly on pull requests.
- **Multi-LLM Support** -- Switch between Anthropic Claude and OpenAI GPT models with a single config change.
- **Configurable Rulesets** -- Create custom review profiles focusing on security, performance, style, bugs, or any combination.
- **Inline Code Suggestions** -- AI provides specific code suggestions using GitHub's suggestion syntax.
- **Analytics Dashboard** -- Track review metrics, issue trends, severity distributions, and scores over time.
- **GitHub OAuth** -- Secure authentication via GitHub OAuth flow with JWT session management.
- **Rate Limiting** -- In-memory sliding-window rate limiter protects the API.
- **Structured Logging** -- JSON-formatted structured logs via structlog.
- **Database Migrations** -- Alembic-managed schema migrations with async support.
- **Comprehensive Tests** -- 20+ test files covering models, API endpoints, services, and utilities.

## Tech Stack

| Layer      | Technology                                              |
| ---------- | ------------------------------------------------------- |
| Backend    | Python 3.11+, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2 |
| Frontend   | React 18, TypeScript, Vite, Tailwind CSS, Recharts      |
| Database   | PostgreSQL (production) / SQLite (development)          |
| LLM        | Anthropic Claude API, OpenAI API                        |
| Auth       | GitHub OAuth, JWT (PyJWT)                               |
| CI/CD      | GitHub Actions (lint, type check, test)                 |
| Infra      | Docker, Docker Compose                                  |

## Project Structure

```
codereview-ai/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── endpoints/
│   │   │   │   ├── analytics.py     # Analytics API
│   │   │   │   ├── auth.py          # GitHub OAuth endpoints
│   │   │   │   ├── repositories.py  # Repository CRUD
│   │   │   │   ├── reviews.py       # Review listing/detail
│   │   │   │   ├── rulesets.py      # Ruleset CRUD
│   │   │   │   └── webhooks.py      # GitHub webhook handler
│   │   │   └── router.py            # Central API router
│   │   ├── core/
│   │   │   ├── config.py            # Settings (pydantic-settings)
│   │   │   ├── database.py          # Async SQLAlchemy engine
│   │   │   ├── logging.py           # Structured logging
│   │   │   ├── rate_limiter.py      # Sliding-window rate limiter
│   │   │   └── security.py          # JWT, OAuth, webhook verification
│   │   ├── models/
│   │   │   └── models.py            # SQLAlchemy ORM models
│   │   ├── schemas/
│   │   │   └── schemas.py           # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── diff_parser.py       # Unified diff parser
│   │   │   ├── github_client.py     # GitHub REST API client
│   │   │   ├── llm_provider.py      # LLM integration (OpenAI/Anthropic)
│   │   │   ├── review_service.py    # Review orchestration
│   │   │   └── webhook_handler.py   # Webhook event routing
│   │   ├── utils/
│   │   │   └── helpers.py           # Utility functions
│   │   └── main.py                  # FastAPI application factory
│   ├── tests/                       # 20+ test files
│   ├── alembic/                     # Database migrations
│   └── alembic.ini
├── frontend/
│   ├── src/
│   │   ├── components/              # Reusable UI components
│   │   ├── pages/                   # Page components
│   │   ├── hooks/                   # Custom React hooks
│   │   ├── utils/                   # API client, helpers
│   │   └── styles/                  # Tailwind CSS
│   ├── package.json
│   └── vite.config.ts
├── .github/workflows/ci.yml         # CI pipeline
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── .env.example
├── LICENSE
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- A GitHub App (for webhooks) or GitHub OAuth App (for authentication)
- An API key from Anthropic or OpenAI

### 1. Clone and Configure

```bash
git clone https://github.com/DeanKrotzer1111/codereview-ai.git
cd codereview-ai
cp .env.example .env
# Edit .env with your API keys and GitHub App credentials
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Docker (Alternative)

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000` and the dashboard at `http://localhost:5173`.

## API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

| Method | Endpoint                  | Description                    |
| ------ | ------------------------- | ------------------------------ |
| GET    | `/health`                 | Health check                   |
| GET    | `/api/auth/login`         | Get GitHub OAuth URL           |
| POST   | `/api/auth/callback`      | Exchange OAuth code for JWT    |
| GET    | `/api/reviews`            | List reviews (paginated)       |
| GET    | `/api/reviews/{id}`       | Get review details             |
| GET    | `/api/repositories`       | List registered repositories   |
| POST   | `/api/repositories`       | Register a repository          |
| PATCH  | `/api/repositories/{id}`  | Update repository settings     |
| GET    | `/api/rulesets`           | List review rulesets           |
| POST   | `/api/rulesets`           | Create a ruleset               |
| PATCH  | `/api/rulesets/{id}`      | Update a ruleset               |
| GET    | `/api/analytics`          | Dashboard analytics            |
| POST   | `/api/webhooks/github`    | GitHub webhook receiver        |

## Running Tests

```bash
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing
```

Test coverage includes:
- **Model tests**: User, Repository, Review, RuleSet, PRComment
- **API tests**: All endpoints, auth, pagination, error handling
- **Service tests**: Diff parser, LLM provider, review service, webhook handler
- **Utility tests**: Helpers, security, rate limiter, configuration

## Setting Up the GitHub App

1. Go to **GitHub Settings > Developer settings > GitHub Apps > New GitHub App**
2. Set the webhook URL to `https://your-domain.com/api/webhooks/github`
3. Subscribe to **Pull request** events
4. Set permissions: Pull requests (Read & Write), Contents (Read)
5. Generate a private key and save it
6. Install the app on your repositories

## Screenshots

> Screenshots will be added after deployment. The dashboard includes:
> - Review history with filtering and pagination
> - Repository configuration with auto-review toggle
> - Ruleset editor with category selection
> - Analytics charts (severity distribution, category breakdown, score trends)
> - Settings page with LLM provider selection

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
