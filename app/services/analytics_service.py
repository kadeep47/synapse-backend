"""
Synapse – Analytics Service
Aggregates attempt data to produce per-user statistics.
Called by ARQ workers — not directly on API requests.
"""
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attempt import Attempt
from app.models.question import Question
from app.models.quiz_session import QuizSession
from app.models.battle_session import BattleSession
from app.schemas.analytics import UserAnalytics, TopicStats
from app.utils.enums import SessionStatus


class AnalyticsService:

    @staticmethod
    async def get_user_analytics(
        db: AsyncSession, user_id: uuid.UUID
    ) -> UserAnalytics:
        """
        Build a full analytics snapshot for a user.
        Aggregates over all attempts, quiz sessions, and battles.
        """
        # All attempts by this user with joined question data
        result = await db.execute(
            select(Attempt, Question)
            .join(Question, Attempt.question_id == Question.id)
            .where(Attempt.user_id == user_id)
        )
        rows = result.all()

        if not rows:
            return UserAnalytics(
                total_attempts=0,
                total_correct=0,
                overall_accuracy=0.0,
                average_time_seconds=0.0,
                topic_stats=[],
                weak_topics=[],
                strong_topics=[],
                quiz_sessions_completed=0,
                battles_played=0,
                battles_won=0,
            )

        # Aggregate by topic
        topic_data: dict[str, dict] = {}
        total_time = 0.0
        total_correct = 0

        for attempt, question in rows:
            total_time += attempt.time_taken
            if attempt.is_correct:
                total_correct += 1

            for tag in question.topic_tags:
                if tag not in topic_data:
                    topic_data[tag] = {"total": 0, "correct": 0, "time": 0.0}
                topic_data[tag]["total"] += 1
                topic_data[tag]["time"] += attempt.time_taken
                if attempt.is_correct:
                    topic_data[tag]["correct"] += 1

        total_attempts = len(rows)
        overall_accuracy = total_correct / total_attempts if total_attempts else 0.0
        avg_time = total_time / total_attempts if total_attempts else 0.0

        topic_stats = []
        weak_topics = []
        strong_topics = []

        for topic, data in topic_data.items():
            accuracy = data["correct"] / data["total"] if data["total"] else 0.0
            avg_topic_time = data["time"] / data["total"] if data["total"] else 0.0
            topic_stats.append(
                TopicStats(
                    topic=topic,
                    total_attempts=data["total"],
                    correct_attempts=data["correct"],
                    accuracy=round(accuracy, 4),
                    average_time_seconds=round(avg_topic_time, 2),
                )
            )
            if accuracy < 0.5:
                weak_topics.append(topic)
            elif accuracy >= 0.8:
                strong_topics.append(topic)

        # Quiz sessions
        qs_result = await db.execute(
            select(func.count(QuizSession.id)).where(
                QuizSession.user_id == user_id,
                QuizSession.status == SessionStatus.COMPLETED,
            )
        )
        quiz_sessions_completed = qs_result.scalar() or 0

        # Battles
        battles_result = await db.execute(
            select(func.count(BattleSession.id)).where(
                (BattleSession.player1_id == user_id)
                | (BattleSession.player2_id == user_id)
            )
        )
        battles_played = battles_result.scalar() or 0

        battles_won_result = await db.execute(
            select(func.count(BattleSession.id)).where(
                BattleSession.winner_id == user_id
            )
        )
        battles_won = battles_won_result.scalar() or 0

        return UserAnalytics(
            total_attempts=total_attempts,
            total_correct=total_correct,
            overall_accuracy=round(overall_accuracy, 4),
            average_time_seconds=round(avg_time, 2),
            topic_stats=topic_stats,
            weak_topics=weak_topics,
            strong_topics=strong_topics,
            quiz_sessions_completed=quiz_sessions_completed,
            battles_played=battles_played,
            battles_won=battles_won,
        )
