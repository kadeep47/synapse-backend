"""
Synapse – ARQ Worker Settings
Defines ARQ WorkerSettings: task functions, Redis DSN, cron jobs.
Run the worker with: arq app.workers.arq_settings.WorkerSettings
"""
from arq import cron
from arq.connections import RedisSettings

from app.core.config import settings


def get_redis_settings() -> RedisSettings:
    """Parse Redis DSN for ARQ (different pool from main app)."""
    url = settings.arq_redis_url
    # arq expects host/port/db separately; parse from URL
    import urllib.parse
    parsed = urllib.parse.urlparse(url)
    return RedisSettings(
        host=parsed.hostname or "localhost",
        port=parsed.port or 6379,
        database=int(parsed.path.lstrip("/") or "0"),
    )


class WorkerSettings:
    """
    ARQ worker configuration.
    All async task functions must be listed in `functions`.
    """
    redis_settings = get_redis_settings()

    functions = [
        # Imported lazily to avoid circular imports at module load
        "app.workers.tasks.analytics_tasks.process_attempt_made",
        "app.workers.tasks.analytics_tasks.process_quiz_completed",
        "app.workers.tasks.leaderboard_tasks.process_leaderboard_update",
        "app.workers.tasks.leaderboard_tasks.process_speedrun_completed",
        "app.workers.tasks.elo_tasks.process_battle_finished",
        "app.workers.tasks.elo_tasks.process_elo_update",
    ]

    cron_jobs = [
        # Weekly leaderboard cleanup — runs every Monday at 00:00 UTC
        cron(
            "app.workers.scheduler.reset_weekly_leaderboard",
            weekday=0,   # Monday
            hour=0,
            minute=0,
        ),
    ]

    on_startup = None   # Hook for DB pool init if needed
    on_shutdown = None  # Hook for cleanup
    max_jobs = 10
    job_timeout = 300   # 5 minutes max per job
