# 🧠 Synapse – Real-Time Competitive Medical Quiz Platform

> A **stateful, event-driven, real-time competitive quiz backend** built with FastAPI.  
> Designed as a service-oriented monolith that can be incrementally extracted into microservices.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)](https://postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-7-red)](https://redis.io)
[![Python](https://img.shields.io/badge/Python-3.11+-yellow)](https://python.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue)](https://docker.com)

---

## 📋 Table of Contents

1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Features Implemented](#features-implemented)
4. [Prerequisites](#prerequisites)
5. [Quick Start (Docker — Recommended)](#quick-start-docker)
6. [Local Development Setup](#local-development-setup)
7. [Database Migrations](#database-migrations)
8. [Seeding Questions](#seeding-questions)
9. [Running the Application](#running-the-application)
10. [API Documentation](#api-documentation)
11. [Running Tests](#running-tests)
12. [WebSocket Testing](#websocket-testing)
13. [Project Structure](#project-structure)
14. [Environment Variables](#environment-variables)
15. [Future Integrations (AI Agent Guide)](#future-integrations)

---

## System Overview

Synapse is a **gamified medical quiz system** supporting:

| Mode | Description | Status |
|---|---|---|
| **Practice Mode** | Topic/difficulty-based quiz sessions | ✅ Implemented |
| **Speed Run Mode** | Timed quiz with speed bonuses | ✅ Implemented |
| **Battle Mode (WS)** | Real-time 1v1 competitive battles via WebSocket | 🔧 Stub ready |
| **Matchmaking** | ELO-based player pairing queue | 🔧 Stub ready |
| **Leaderboards** | Global, weekly, per-topic (Redis) | ✅ Implemented |
| **Analytics** | Per-user accuracy, weak topics | ✅ Implemented |
| **ELO System** | Deterministic rating with rank tiers | ✅ Implemented |
| **AI Explanations** | LLM-ready explanation hook | 🔧 Placeholder |

---

## Architecture

```
Client (Web + Mobile)
        │
        ├── REST  ──────────────────────────── FastAPI  ──┐
        │   /api/v1/*                                     │
        └── WebSocket ─────────────────────── /ws/*       │
                                                          │
                          ┌───────────────────────────────┘
                          ▼
                     API Layer (Routes)
                          │
                   Service Layer (Engines)
                   (Quiz, ELO, Leaderboard, Analytics)
                          │
              ┌───────────┴────────────┐
         Session Managers          Event Publisher
         (Redis Cache +            (Redis Queue)
          Pub/Sub State)                │
                                       ▼
                                  ARQ Workers
                              (Leaderboard, ELO, Analytics)
                          │
              ┌───────────┴────────────┐
         PostgreSQL                 Redis
       (Source of Truth)        (Sorted Sets,
                                 Pub/Sub, Cache)
```

---

## Features Implemented

### ✅ Core Systems
- **JWT Auth** — Access token (30min) + Refresh token rotation
- **Multi-device sessions** — Web + Mobile simultaneous login
- **Quiz Engine** — Difficulty progression, topic-based selection, adaptive hooks
- **Speed Run Engine** — Time-bounded sessions with speed bonuses
- **ELO Service** — Pure deterministic ELO calculation (default 1000)
- **Leaderboard** — Redis Sorted Sets (global + weekly + per-topic)
- **Analytics** — Per-user accuracy, weak/strong topic detection
- **Event System** — `attempt_made`, `quiz_completed`, `battle_finished` events
- **ARQ Workers** — Async background processing (analytics, leaderboard, ELO)

### ✅ API Endpoints
| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/api/v1/auth/register` | POST | Register user |
| `/api/v1/auth/login` | POST | Login (returns JWT pair) |
| `/api/v1/auth/refresh` | POST | Rotate refresh token |
| `/api/v1/auth/logout` | POST | Logout device |
| `/api/v1/users/me` | GET | My profile with rank tier |
| `/api/v1/users/me` | PUT | Update profile |
| `/api/v1/users/me/sessions` | GET | List active device sessions |
| `/api/v1/questions/` | POST | Create question |
| `/api/v1/questions/` | GET | List/filter questions |
| `/api/v1/quiz/sessions` | POST | Start practice session |
| `/api/v1/quiz/sessions/{id}` | GET | Get session state |
| `/api/v1/quiz/sessions/{id}/question` | GET | Get current question |
| `/api/v1/quiz/sessions/{id}/answer` | POST | Submit answer |
| `/api/v1/quiz/sessions/{id}/result` | GET | Get final result |
| `/api/v1/quiz/sessions/{id}/abandon` | POST | Abandon session |
| `/api/v1/quiz/speedrun` | POST | Start speedrun |
| `/api/v1/leaderboard/global` | GET | Global leaderboard |
| `/api/v1/leaderboard/weekly` | GET | Weekly leaderboard |
| `/api/v1/leaderboard/topic/{topic}` | GET | Topic leaderboard |
| `/api/v1/leaderboard/me` | GET | My ranks |
| `/api/v1/analytics/me` | GET | My analytics |
| `/api/v1/elo/me` | GET | My ELO + rank tier |
| `/api/v1/battle/{id}` | GET | Battle session info |
| `/ws/battle/{battle_id}?token=JWT` | WS | Live battle |
| `/ws/matchmaking?token=JWT&elo=N` | WS | Matchmaking queue |

---

## Prerequisites

- **Docker Desktop** (recommended) OR:
  - Python 3.11+
  - PostgreSQL 16
  - Redis 7

---

## Quick Start (Docker)

```bash
# 1. Clone and enter project
cd /path/to/synapse

# 2. Copy environment file
cp .env.example .env

# 3. Start all services (API + Worker + DB + Redis)
docker compose up -d

# 4. Wait ~15 seconds for DB to initialize, then seed questions
docker compose exec api python scripts/seed_questions.py

# 5. Open interactive API docs
open http://localhost:8000/docs
```

The API will be live at **http://localhost:8000**

---

## Local Development Setup

### 1. Create virtual environment

```bash
cd synapse-backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Start PostgreSQL and Redis locally

```bash
# Using Docker for just the infrastructure
docker run -d --name synapse_pg \
  -e POSTGRES_USER=synapse \
  -e POSTGRES_PASSWORD=synapse \
  -e POSTGRES_DB=synapse_db \
  -p 5432:5432 postgres:16-alpine

docker run -d --name synapse_redis \
  -p 6379:6379 redis:7-alpine
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local Docker setup above)
```

### 4. Run migrations

```bash
alembic upgrade head
```

### 5. Seed questions

```bash
python scripts/seed_questions.py
```

### 6. Start the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 7. Start the ARQ worker (separate terminal)

```bash
arq app.workers.arq_settings.WorkerSettings
```

---

## Database Migrations

```bash
# Apply all migrations
alembic upgrade head

# Create a new migration after model changes
alembic revision --autogenerate -m "add_feature_x"

# Downgrade one step
alembic downgrade -1

# View migration history
alembic history
```

---

## Seeding Questions

```bash
# Seed 35 real medical questions (12 specialties)
python scripts/seed_questions.py
```

Topics covered:
- Anatomy, Physiology, Biochemistry
- Pharmacology, Pathology, Microbiology
- Medicine, Surgery, Obstetrics
- Paediatrics, Psychiatry, Community Medicine, Forensic Medicine

---

## Running the Application

```bash
# Docker (all services):
docker compose up -d
docker compose logs -f api       # Follow API logs
docker compose logs -f worker    # Follow worker logs

# Shutdown:
docker compose down

# Reset everything (including DB volume):
docker compose down -v
```

---

## API Documentation

Once running, access the full interactive docs at:

| URL | Description |
|---|---|
| http://localhost:8000/docs | Swagger UI (interactive) |
| http://localhost:8000/redoc | ReDoc (readable) |
| http://localhost:8000/openapi.json | OpenAPI schema |

### End-to-End Test Flow (via Swagger UI)

1. **Register** → `POST /api/v1/auth/register`
2. **Login** → `POST /api/v1/auth/login` → copy `access_token`
3. **Authorize** → Click **Authorize** button in Swagger, paste token
4. **Start session** → `POST /api/v1/quiz/sessions` with `{"session_type": "practice", "question_count": 5}`
5. **Get question** → `GET /api/v1/quiz/sessions/{id}/question`
6. **Submit answer** → `POST /api/v1/quiz/sessions/{id}/answer`
7. **Check result** → `GET /api/v1/quiz/sessions/{id}/result`
8. **Check leaderboard** → `GET /api/v1/leaderboard/global`
9. **Check analytics** → `GET /api/v1/analytics/me`

### Example: Start a Quiz Session

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Dr. Smith", "email": "smith@example.com", "password": "SecurePass123!"}'

# Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "smith@example.com", "password": "SecurePass123!", "device_type": "web"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Start practice session
curl -X POST http://localhost:8000/api/v1/quiz/sessions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"session_type": "practice", "question_count": 5}'
```

---

## Running Tests

```bash
# Unit tests only (no DB required)
pytest app/tests/test_elo.py app/tests/test_leaderboard.py -v

# All tests (requires PostgreSQL test DB: synapse_test_db)
# Create test DB first:
docker exec synapse_db psql -U synapse -c "CREATE DATABASE synapse_test_db;"

# Run all tests
pytest app/tests/ -v --asyncio-mode=auto

# With coverage report
pytest app/tests/ --cov=app --cov-report=html -v
```

---

## WebSocket Testing

### Battle WebSocket (wscat / Postman)

```bash
# Install wscat
npm install -g wscat

# Get your JWT token first (from login endpoint)
TOKEN="your.jwt.token.here"
BATTLE_ID="your-battle-uuid"

wscat -c "ws://localhost:8000/ws/battle/$BATTLE_ID?token=$TOKEN"

# Send an answer:
> {"event": "answer_submit", "data": {"question_id": "uuid", "selected_answers": ["A"], "time_taken": 5.2}}

# Send heartbeat:
> {"event": "heartbeat"}
```

### Matchmaking WebSocket

```bash
wscat -c "ws://localhost:8000/ws/matchmaking?token=$TOKEN&elo=1000"
# Server will update you on queue status every 2 seconds
```

---

## Project Structure

```
synapse/
├── app/
│   ├── main.py                    # 🚀 App entry point
│   ├── api/
│   │   └── v1/
│   │       ├── router.py          # REST router aggregate
│   │       ├── ws_router.py       # WebSocket router
│   │       └── endpoints/
│   │           ├── auth.py        # Register, login, refresh, logout
│   │           ├── users.py       # Profile management
│   │           ├── questions.py   # Question CRUD
│   │           ├── quiz.py        # Session lifecycle + answer submit
│   │           ├── leaderboard.py # Rankings
│   │           ├── analytics.py   # User stats
│   │           ├── battle.py      # Battle info (REST)
│   │           ├── elo.py         # ELO/rank info
│   │           └── ws/
│   │               ├── battle_ws.py      # 🔴 Live battle WebSocket
│   │               └── matchmaking_ws.py # 🔴 Matchmaking WebSocket
│   ├── core/
│   │   ├── config.py              # Settings via Pydantic
│   │   ├── database.py            # Async SQLAlchemy engine
│   │   ├── redis.py               # Redis pool
│   │   ├── security.py            # JWT + refresh tokens
│   │   └── dependencies.py        # FastAPI DI (db, redis, user)
│   ├── models/                    # SQLAlchemy ORM (DB layer only)
│   │   ├── user.py + DeviceSession
│   │   ├── question.py            # Multi-answer, multi-tag JSONB
│   │   ├── attempt.py
│   │   ├── quiz_session.py        # Stateful session
│   │   ├── battle_session.py      # State machine
│   │   ├── matchmaking_queue.py
│   │   └── match.py               # Historical record
│   ├── schemas/                   # Pydantic v2 (API layer only)
│   ├── services/                  # Business logic engines
│   │   ├── quiz_engine.py         # 🧠 Core quiz logic
│   │   ├── elo_service.py         # ⚔️ ELO calculation
│   │   ├── leaderboard_service.py # 🏆 Redis sorted sets
│   │   ├── analytics_service.py   # 📊 User stats
│   │   ├── speedrun_service.py    # 🏁 Time-bounded sessions
│   │   ├── battle_service.py      # State machine transitions
│   │   ├── matchmaking_service.py # Queue management (stub)
│   │   └── explanation_service.py # 🤖 AI-ready explanation hook
│   ├── sessions/                  # Stateful session managers
│   │   ├── quiz_session_manager.py   # Redis ↔ Postgres bridge
│   │   ├── battle_session_manager.py # Redis Pub/Sub
│   │   └── matchmaking_manager.py    # Redis queue state
│   ├── events/                    # Event-driven layer
│   │   ├── event_types.py         # Enum: attempt_made etc.
│   │   ├── event_publisher.py     # Publish to Redis queue
│   │   └── event_handlers.py      # Handler registry
│   ├── workers/                   # ARQ background workers
│   │   ├── arq_settings.py        # Worker config + cron
│   │   ├── scheduler.py           # Weekly leaderboard reset
│   │   └── tasks/
│   │       ├── analytics_tasks.py
│   │       ├── leaderboard_tasks.py
│   │       └── elo_tasks.py
│   ├── middleware/
│   │   ├── rate_limiter.py        # Redis sliding window
│   │   └── anti_cheat.py          # Dedup + timing validation
│   ├── utils/
│   │   ├── enums.py               # All shared enums
│   │   ├── constants.py           # Game constants
│   │   └── helpers.py             # Utility functions
│   ├── db/
│   │   ├── base.py                # Alembic model collector
│   │   └── migrations/            # Alembic migrations
│   └── tests/
│       ├── conftest.py            # Fixtures
│       ├── test_auth.py
│       ├── test_quiz.py
│       ├── test_users.py
│       ├── test_leaderboard.py
│       └── test_elo.py
├── scripts/
│   └── seed_questions.py          # 35 real medical questions
├── docker-compose.yml
├── Dockerfile
├── alembic.ini
├── pyproject.toml
├── AGENTS.md
├── CLAUDE.md
├── TODO.md
├── CHANGELOG.md
├── docs/
└── .env.example
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `APP_DEBUG` | `true` | Enables debug mode and wildcard CORS |
| `CORS_ORIGINS` | `""` | Comma-separated allowed origins when `APP_DEBUG=false` |
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async DB URL (asyncpg) |
| `DATABASE_URL_SYNC` | `postgresql://...` | Sync DB URL (Alembic only) |
| `REDIS_URL` | `redis://localhost:6379/0` | Main Redis |
| `ARQ_REDIS_URL` | `redis://localhost:6379/1` | Worker Redis (separate DB) |
| `SECRET_KEY` | — | JWT signing secret (change in prod!) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token TTL |
| `DEFAULT_ELO_RATING` | `1000` | New user ELO |
| `ELO_K_FACTOR` | `32` | ELO sensitivity |
| `RATE_LIMIT_REQUESTS` | `100` | Requests per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate limit window |

---

## Future Integrations (AI Agent Guide)

This section is specifically for AI agents picking up this codebase.

### 1. Plug in an LLM for Explanations

**File:** `app/services/explanation_service.py`  
**Method:** `_generate_ai_explanation()`  
Replace the method body with an OpenAI/Gemini API call. The interface is fixed — no other code changes needed.

```python
# Current: returns static text
# Future: replace with:
response = await openai_client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": build_prompt(question, selected_answers)}]
)
return response.choices[0].message.content
```

### 2. Implement Real-Time Battle Logic

**Files:** 
- `app/sessions/battle_session_manager.py` — Pub/Sub state already wired
- `app/api/v1/endpoints/ws/battle_ws.py` — WS handler ready
- `app/services/battle_service.py` — State machine transitions implemented

**What to add:** Answer evaluation logic in the WS handler's `answer_submit` branch (currently broadcasts raw events).

### 3. Implement Matchmaking Queue

**File:** `app/services/matchmaking_service.py`  
Replace `raise NotImplementedError(...)` with Redis sorted set (`ZADD`/`ZRANGEBYSCORE`) implementation.

### 4. Scale WebSockets Horizontally

Use Redis Pub/Sub (already in `battle_session_manager.py`). When adding a second API instance, both subscribe to the same Redis channel — no code changes needed.

### 5. Add Admin Role

Add `is_admin: bool` field to `User` model, then guard question creation and other admin endpoints with:
```python
if not current_user.is_admin:
    raise HTTPException(403, "Admin access required")
```

---

## Rank Tiers

| Tier | ELO Range |
|---|---|
| 🥉 Bronze | 0 – 1199 |
| 🥈 Silver | 1200 – 1499 |
| 🥇 Gold | 1500 – 1799 |
| 💎 Platinum | 1800 – 2099 |
| 💠 Diamond | 2100 – 2399 |
| 👑 Master | 2400+ |

New users start at **ELO 1000 (Bronze)**.

---

## Medical Topics Supported

`anatomy` · `physiology` · `biochemistry` · `pharmacology` · `pathology` · `microbiology` · `medicine` · `surgery` · `obstetrics` · `paediatrics` · `psychiatry` · `community_medicine` · `forensic_medicine` · `radiology` · `orthopaedics` · `dermatology` · `ent` · `ophthalmology`

---

## License

MIT — Built for educational purposes.
