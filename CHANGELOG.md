# Changelog

All notable changes to this project are documented here.

## 2026-12-29

### Added
- Added regression unit tests in `app/tests/test_cleanup_fixes.py` covering
  leaderboard key prefixes, ARQ DSN parsing, rate limiter sorted-set uniqueness,
  and ISO 53-week rollover.
- Added `CORS_ORIGINS` setting in `app/core/config.py` and `.env.example` for
  production CORS configuration.
- Added `CHANGELOG.md`, `docs/decisions.md`, and `docs/prompts/` tracking files.

### Changed
- Extracted `_to_session_public()` in `app/api/v1/endpoints/quiz.py` to remove
  duplicated `QuizSessionPublic` construction across three endpoints.
- Updated `app/workers/tasks/elo_tasks.py` to avoid querying `users` twice in
  `process_battle_finished`.
- Updated `app/utils/helpers.py` so `weekly_leaderboard_key` and
  `topic_leaderboard_key` respect configured Redis key prefixes from `settings`.
- Updated `README.md` (removed hardcoded local path, documented `APP_DEBUG` and
  `CORS_ORIGINS`, updated project structure), `.env.example` (fixed token TTL
  comment), and docstrings in `auth.py`, `questions.py`, `ws_router.py`,
  `analytics_service.py`, and `scripts/seed_questions.py`.

### Fixed
- Fixed invalid `func.sum(func.cast(Attempt.is_correct, type_=None))` in
  `GET /api/v1/quiz/sessions/{id}/result` by using
  `func.count(Attempt.id).filter(Attempt.is_correct.is_(True))`.
- Fixed same-timestamp collision in `RateLimiterMiddleware` by using unique
  sorted-set members (`f"{now}:{uuid.uuid4().hex}"`).
- Fixed ISO week rollover bug in `reset_weekly_leaderboard` by deriving the
  previous week via `now - timedelta(days=7)`.
- Fixed `get_redis_settings()` in `app/workers/arq_settings.py` to use
  `RedisSettings.from_dsn()` so Redis credentials are preserved.
- Ensured `scripts/seed_questions.py` disposes its SQLAlchemy engine in a
  `finally` block even when seeding is skipped.

### Removed
- Removed duplicate unused `EventType` enum from `app/utils/enums.py`
  (canonical enum lives in `app/events/event_types.py`).
- Removed unused imports and redundant statements across endpoints, models,
  schemas, services, sessions, core modules, tests, and `scripts/seed_questions.py`.
- Removed duplicate `httpx>=0.27.0` entry from `[project.optional-dependencies].dev`
  in `pyproject.toml`.
