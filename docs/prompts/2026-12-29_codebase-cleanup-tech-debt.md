# Prompt Log: 2026-12-29 — Codebase cleanup and tech-debt pass

- **Date:** 2026-12-29
- **Branch:** `chore/2026-12-28_dev/codebase-cleanup-tech-debt`
- **Tool:** Antigravity
- **Model:** Gemini Helium (Medium)

## Prompt (redacted)

Execute the staged codebase cleanup, tech-debt removal, and optimisation MR for
the public repo `kadeep47/synapse-backend` (PR #2):

- Clean up dead code, unused imports/deps, duplication, and technical debt per
  `TODO.md`.
- Align docs (`README.md`, `AGENTS.md`, `.env.example`), config, and behaviour.
- Apply safe structural/performance optimisations and fix broken code/lint.
- Maintain public-repo safety (no secrets, `.env`, private data, or files > 5 MB).
- Update `TODO.md`, `CHANGELOG.md`, `docs/decisions.md`, and this prompt log.
- Verify locally, commit with conventional commits, and push without merging.

## Outcome

- Fixed bugs in `quiz.py` (`get_session_result` SQL count), `rate_limiter.py`
  (unique sorted-set member), `scheduler.py` (ISO 53-week rollover),
  `arq_settings.py` (`RedisSettings.from_dsn()`), `helpers.py` (configured
  leaderboard prefixes), and `scripts/seed_questions.py` (`engine.dispose()` in
  `finally`).
- Removed unused imports, redundant code, duplicate `EventType` enum, duplicate
  `httpx` dev dependency, hardcoded local path in `README.md`, and hardcoded
  placeholder CORS domain in `app/main.py`.
- Extracted `_to_session_public()` in `app/api/v1/endpoints/quiz.py` and
  eliminated the duplicate user query in `elo_tasks.py`.
- Added `app/tests/test_cleanup_fixes.py` (4 regression tests).
- Updated `TODO.md`, `CHANGELOG.md`, `docs/decisions.md`, and `docs/prompts/`.
- Verified:
  - `ruff check --select=F401,F811,F822,F823 app scripts` → passed.
  - `pytest app/tests/test_elo.py app/tests/test_leaderboard.py app/tests/test_cleanup_fixes.py -v` → 16 passed in 0.10s.
  - Import check for `app.main:app` and `WorkerSettings` → OK.

## Handoff

- **Not run:** Integration tests (`test_auth.py`, `test_quiz.py`,
  `test_users.py`) require running PostgreSQL (`synapse_test_db`) and Redis
  (plus initializing/overriding Redis in `app/tests/conftest.py` for protected
  routes).
- **Follow-ups left out of scope:**
  - Implement access-token JTI revocation in `POST /api/v1/auth/logout`.
  - Add admin role check to `POST /api/v1/questions/`.
  - Implement matchmaking queue (`matchmaking_service.py`) and battle answer
    scoring (`battle_ws.py`).
  - Consider adding a repo-local `scripts/check-all.sh` / `check-tracking.sh`
    if desired.
  - Configure `asyncio_default_fixture_loop_scope` in `pyproject.toml` to clear
    the pytest-asyncio deprecation warning.
