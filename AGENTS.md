# Synapse backend: guide for AI agents

Shared rules: [kadeep47/agents-workflow](https://github.com/kadeep47/agents-workflow) `AGENTS.md` (a private rule book; if you can't open it, the rules below are enough to work here). This file adds what is specific to this repo and wins on conflicts.

## What this is
Backend for Synapse, a real-time competitive medical quiz platform: FastAPI, PostgreSQL, Redis and WebSockets, built as a service-oriented monolith that can be split into services later. Covers practice sessions, live matches, Elo ratings and leaderboards.

## Layout
- `app/main.py`: FastAPI app.
- `app/api/`, `app/schemas/`, `app/models/`, `app/db/`: routes, Pydantic schemas, SQLAlchemy models, database setup.
- `app/services/`, `app/sessions/`, `app/events/`, `app/workers/`: business logic, live quiz sessions, events, background work.
- `app/tests/`: pytest (`conftest.py`, auth, Elo, leaderboard, quiz, users).
- `alembic.ini` + migrations; `scripts/seed_questions.py`; `Dockerfile`, `docker-compose.yml`.

## Commands
- Run everything: `docker compose up -d`, then `docker compose exec api python scripts/seed_questions.py`
- Local install: `pip install -e '.[dev]'`, `alembic upgrade head`, `uvicorn app.main:app --reload`
- Unit tests (no DB): `pytest app/tests/test_elo.py app/tests/test_leaderboard.py -v`
- All tests: `pytest` (needs the `synapse_test_db` PostgreSQL database; see README)

## Default stack status
| Service | Status |
|---|---|
| Trigger.dev | not set up |
| PostHog | not set up |
| Upstash | not set up |
| Sentry | not set up |
| Resend | not set up |

## Repo rules
1. Test first; run the suite before saying done. Test through the API (httpx client), not by asserting on mocks.
2. Public repo: anyone can read it. Never commit secrets, `.env` files, personal data or employer code, and open a PR for every change; the owner reviews and merges.
3. Config comes from `.env` (see `.env.example`); never commit real values.
4. Schema changes go through an Alembic migration in the same PR.
5. The default branch is `dev`. Branch per change named `<type>/<YYYY-MM-DD>_dev/<short-description>`, PR into `dev`.

## TODO

`TODO.md` tracks this repo's feature and implementation work. Check it before starting work, and keep it current: every entry says why it is needed, when it is needed, and its timeline.
