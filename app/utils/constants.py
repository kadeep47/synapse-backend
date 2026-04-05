"""
Synapse – Application Constants
"""

# ── ELO ──────────────────────────────────────────────────────────────────────
ELO_DEFAULT = 1000
ELO_K_FACTOR = 32

RANK_TIER_THRESHOLDS = {
    "bronze": (0, 1199),
    "silver": (1200, 1499),
    "gold": (1500, 1799),
    "platinum": (1800, 2099),
    "diamond": (2100, 2399),
    "master": (2400, float("inf")),
}

# ── Quiz Engine ───────────────────────────────────────────────────────────────
QUIZ_DEFAULT_QUESTION_COUNT = 10
QUIZ_MAX_QUESTION_COUNT = 50
SPEEDRUN_SESSION_DURATION_SECONDS = 120  # 2 minutes
SPEEDRUN_TIME_BONUS_THRESHOLD_SECONDS = 10  # Answer within this to get bonus

# ── Scoring ───────────────────────────────────────────────────────────────────
SCORE_CORRECT_BASE = 10
SCORE_SPEED_BONUS_MAX = 5
SCORE_WRONG_PENALTY = 0  # No penalty by default (configurable)

# ── Matchmaking ───────────────────────────────────────────────────────────────
MATCHMAKING_ELO_RANGE_INITIAL = 100   # +/- ELO range to search
MATCHMAKING_ELO_RANGE_EXPAND = 50     # Expand by this every 10 seconds
MATCHMAKING_MAX_WAIT_SECONDS = 60     # After which a bot may be paired
MATCHMAKING_BOT_ELO = 1000

# ── Anti-Cheat ────────────────────────────────────────────────────────────────
MIN_ANSWER_TIME_SECONDS = 1   # Below this is suspicious
MAX_ANSWER_TIME_SECONDS = 120 # Above this is a timeout

# ── Token ─────────────────────────────────────────────────────────────────────
ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"

# ── Redis Key Prefixes ────────────────────────────────────────────────────────
REDIS_SESSION_PREFIX = "quiz_session:"
REDIS_BATTLE_PREFIX = "battle_session:"
REDIS_QUEUE_PREFIX = "matchmaking_queue:"
REDIS_RATELIMIT_PREFIX = "ratelimit:"
REDIS_DEDUP_PREFIX = "dedup:"
