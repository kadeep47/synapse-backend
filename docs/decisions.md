# Decisions

Append-only, newest first. Record features added, changed, rejected or removed,
and design choices with their reasoning.

## 2026-12-29 — Keep cleanup PR focused on debt, bugs, and doc alignment

- **Status:** added
- **Context:** PR #2 requested a full codebase cleanup, tech-debt removal, and
  optimisation pass on `synapse-backend` before the next feature iteration.
- **Options considered:**
  1. Rewrite stubs (matchmaking, WS battle scoring, access-token JTI revocation)
     and reformat every line to 88 chars in the same PR.
  2. Fix verified bugs, remove dead/duplicate code and unused imports, align
     docs/config (including removing a hardcoded local path from `README.md`),
     and leave feature stubs and mass reformatting for separate focused PRs.
- **Decision:** Option 2.
- **Why:** Keeps the diff reviewable and low-risk, avoids mixing behaviour
  changes for unfinished features with cleanup, and avoids noisy diffs across
  unrelated data lines in `scripts/seed_questions.py` and Alembic migrations.
- **Revisit when:** Next feature PR implements matchmaking, battle answer
  evaluation, or Redis-backed JTI revocation on logout.

## 2026-12-29 — Consolidate `EventType` in `app/events/event_types.py`

- **Status:** removed (duplicate in `app/utils/enums.py`)
- **Context:** `EventType` was defined in both `app/utils/enums.py` and
  `app/events/event_types.py`, and the two definitions had drifted (`ELO_UPDATE`
  only existed in `app/events/event_types.py`). All callers already imported
  from `app.events.event_types`.
- **Decision:** Remove the unused duplicate from `app/utils/enums.py`.
- **Why:** Single source of truth prevents drift.
- **Revisit when:** Never, unless the events module is restructured.

## 2026-12-29 — Make production CORS origins configurable via `CORS_ORIGINS`

- **Status:** changed
- **Context:** `app/main.py` hardcoded `["https://synapse.yourapp.com"]` when
  `APP_DEBUG=false` and set `allow_credentials=True` even with `allow_origins=["*"]`
  in debug mode.
- **Decision:** Read comma-separated `CORS_ORIGINS` from `Settings` for
  production and set `allow_credentials=not settings.app_debug`.
- **Why:** Removes placeholder domain hardcoding and keeps dev CORS valid under
  the CORS specification.
- **Revisit when:** Deployment environment specifies concrete frontend origins.
