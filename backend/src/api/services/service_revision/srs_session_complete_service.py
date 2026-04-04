from __future__ import annotations
from typing import Any, Dict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from core.srs_session_repo import SrsSessionRepo
from core.srs_progress_repo import SrsProgressRepo  # si tu l'as déjà, sinon on peut inline
from core.gamification_repo import GamificationRepo
from api.services.service_revision.srs_session_summary_service import SrsSessionSummaryService

PARIS_TZ = ZoneInfo("Europe/Paris")
GOAL_DEFAULT = 20
BONUS_POINTS_GOAL = 5

def _now_utc():
    return datetime.now(timezone.utc)

class SrsSessionCompleteService:
    def __init__(self, conn):
        self.conn = conn

    def complete(self, user_id: int, session_id, meta: Dict[str, Any], goal: int = GOAL_DEFAULT) -> Dict[str, Any]:
       
        with self.conn.cursor() as cur:
            try:
                SrsSessionRepo.lock_user_session(cur, user_id)
                SrsSessionRepo.expire_old_active_sessions(cur, user_id, 6 * 3600)
            except Exception:
                pass

            was_active = SrsSessionRepo.any_active(cur, session_id, user_id)
            if was_active:
                SrsSessionRepo.set_completed(cur, session_id, user_id)

            summary_service = SrsSessionSummaryService(self.conn)
            summary = summary_service.get_summary(user_id=user_id, session_id=session_id)

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "srs_session_completed",
                    event_props={
                        "session_id": str(session_id),
                        "total": summary["total"],
                        "reviewed": summary["reviewed"],
                        "avg_quality": summary["avg_quality"],
                        "points_earned": summary["points_earned"],
                        "duration_seconds": summary["duration_seconds"],
                    },
                    context={"meta": meta or {}},
                )

            goal_completed = False
            bonus_points = 0

            now_utc = _now_utc()
            start_utc, end_utc = SrsProgressRepo.get_today_window_utc(now_utc)
            reviewed_today = SrsProgressRepo.count_reviews_in_window(cur, user_id, start_utc, end_utc)

            if int(reviewed_today) >= int(goal):
               
                already = False
                if GamificationRepo.is_enabled(cur):
                    cur.execute(
                        """
                        SELECT 1
                        FROM analytics.events
                        WHERE user_id=%s
                          AND event_name='srs_goal_completed'
                          AND created_at >= %s AND created_at < %s
                        LIMIT 1
                        """,
                        (user_id, start_utc, end_utc),
                    )
                    already = cur.fetchone() is not None

                if not already:
                    goal_completed = True
                    bonus_points = BONUS_POINTS_GOAL

                    if GamificationRepo.is_enabled(cur):
                        GamificationRepo.ensure_user(cur, user_id)
                        GamificationRepo.add_points(cur, user_id, bonus_points)

                        GamificationRepo.log_event(
                            cur,
                            user_id,
                            "srs_goal_completed",
                            event_props={"goal": int(goal), "bonus_points": bonus_points, "reviewed_today": int(reviewed_today)},
                            context={"meta": meta or {}},
                        )

            return {
                "session_id": session_id,
                "completed": True,
                "summary": summary,
                "goal_completed": goal_completed,
                "bonus_points": bonus_points,
            }