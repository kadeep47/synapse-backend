# TODO

## Basic information

This file tracks what this project still needs: features to build and
implementation work to do. Every entry, in either section, must say:

- **Why** — why this is needed at all.
- **When** — when it is needed (the trigger, milestone or date that makes it due).
- **Timeline** — the expected timeline to do it once it is due.

Add new entries under the right section, keep the checkboxes honest, and move
finished entries to the bottom with the date they were done. Record the work in
the commits and in `CHANGELOG.md` where this repo has one.

## Features

Feature work: new capabilities this project should gain. One entry per feature.

<!--
### <Feature name>

- [ ] <What to build, in one or two lines.>
  - **Why:** <why this feature is needed>
  - **When:** <when it is needed — trigger, milestone or date>
  - **Timeline:** <expected timeline once due>
-->

_No feature entries yet._

## Implementation

Implementation work: building, fixing, cleaning up and improving what exists.
One entry per piece of work, each with why, when and timeline as above.

_No open implementation entries._

## Done

- [x] **Codebase cleanup, tech-debt removal and optimisation** (2026-12-29) —
  cleaned up unused imports, dead/duplicate code, stale docstrings, hardcoded
  paths, and correctness bugs across `app/`, `scripts/`, `README.md`,
  `.env.example`, and `pyproject.toml`. Fixed:
  - `app/api/v1/endpoints/quiz.py`: replaced invalid
    `func.sum(func.cast(Attempt.is_correct, type_=None))` with
    `func.count(Attempt.id).filter(Attempt.is_correct.is_(True))`; extracted
    `_to_session_public()` helper to remove 3× duplication; moved scattered
    imports to top.
  - `app/middleware/rate_limiter.py`: used unique Redis sorted-set members
    (`f"{now}:{uuid.uuid4().hex}"`) so same-timestamp requests do not collide;
    moved `jose.jwt` import to top.
  - `app/workers/scheduler.py`: fixed ISO week wraparound using
    `(now - timedelta(days=7)).isocalendar()` instead of assuming 52 weeks.
  - `app/workers/arq_settings.py`: switched to `RedisSettings.from_dsn()` so
    credentials in `ARQ_REDIS_URL` are preserved.
  - `app/workers/tasks/elo_tasks.py`: removed duplicate user query in
    `process_battle_finished`.
  - `app/utils/helpers.py`: used `settings.leaderboard_weekly_key_prefix` and
    `settings.leaderboard_topic_key_prefix` instead of hardcoded prefixes.
  - `app/utils/enums.py`: removed duplicate unused `EventType` (canonical copy
    is `app/events/event_types.py`).
  - `app/core/database.py` & `app/core/security.py`: removed redundant
    `session.close()` inside context manager and redundant `try/except: raise`.
  - `app/core/config.py` & `app/main.py`: made production CORS origins
    configurable via `CORS_ORIGINS` instead of hardcoding a placeholder domain.
  - `scripts/seed_questions.py`: ensured `engine.dispose()` runs in `finally`,
    fixed `DATABASE_URL` docstring, removed unused `Difficulty` import and
    duplicate `import sys`.
  - `README.md`, `.env.example`, `pyproject.toml`: replaced personal local path
    in `README.md`, documented `APP_DEBUG`/`CORS_ORIGINS`, fixed `# Token TTLs`
    comment, removed duplicate `httpx` dependency in `[dev]`.
  - Added regression unit tests in `app/tests/test_cleanup_fixes.py`.
  - Verified: `ruff check --select=F401,F811,F822,F823 app scripts` passed,
    `pytest app/tests/test_elo.py app/tests/test_leaderboard.py app/tests/test_cleanup_fixes.py -v`
    passed (16/16), and `app.main:app` / `WorkerSettings` import check passed.
    DB-backed integration tests (`test_auth.py`, `test_quiz.py`, `test_users.py`)
    were not run in this pass because `synapse_test_db` and Redis were not
    started.
  - **Why:** every idea here has gone through multiple iterations and changes
    without a dedicated cleanup pass, so debt and misalignment accumulate.
  - **When:** before the next feature iteration on this repo, or whenever an
    agent next picks this repo up — whichever comes first.
  - **Timeline:** completed in one focused pass on 2026-12-29.
