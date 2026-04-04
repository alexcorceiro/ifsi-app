from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

PARIS_TZ = ZoneInfo("Europe/Paris")

class SrsProgressRepo:
    @staticmethod
    def get_today_window_utc(now_utc: datetime) -> Tuple[datetime, datetime]:
        now_paris = now_utc.astimezone(PARIS_TZ)
        start_paris = now_paris.replace(hour=0, minute=0, second=0, microsecond=0)
        end_paris = start_paris + timedelta(days=1)
        return start_paris.astimezone(ZoneInfo("UTC")), end_paris.astimezone(ZoneInfo("UTC"))

    @staticmethod
    def count_reviews_in_window(cur, user_id: int, start_utc: datetime, end_utc: datetime) -> int:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.srs_reviews
            WHERE user_id=%s AND reviewed_at >= %s AND reviewed_at < %s
            """,
            (user_id, start_utc, end_utc),
        )
        return int(cur.fetchone()[0])

    @staticmethod
    def avg_quality_in_window(cur, user_id: int, start_utc: datetime, end_utc: datetime) -> float:
        cur.execute(
            """
            SELECT COALESCE(AVG(quality), 0)::float
            FROM revision.srs_reviews
            WHERE user_id=%s AND reviewed_at >= %s AND reviewed_at < %s
            """,
            (user_id, start_utc, end_utc),
        )
        return float(cur.fetchone()[0])

    @staticmethod
    def list_qualities_in_window(cur, user_id: int, start_utc: datetime, end_utc: datetime) -> List[int]:
        cur.execute(
            """
            SELECT quality
            FROM revision.srs_reviews
            WHERE user_id=%s AND reviewed_at >= %s AND reviewed_at < %s
            """,
            (user_id, start_utc, end_utc),
        )
        rows = cur.fetchall() or []
        if rows and isinstance(rows[0], dict):
            return [int(r["quality"]) for r in rows]
        return [int(r[0]) for r in rows]

    @staticmethod
    def due_remaining(cur, user_id: int) -> int:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.srs_schedules
            WHERE user_id=%s AND due_at <= NOW()
            """,
            (user_id,),
        )
        return int(cur.fetchone()[0])

    @staticmethod
    def get_gamification_profile(cur, user_id: int) -> Optional[Dict[str, Any]]:
   
        cur.execute("SELECT to_regclass('revision.gamification_users') AS t;")
        row = cur.fetchone()
        t = row["t"] if isinstance(row, dict) else row[0]
        if t is None:
            return None

        cur.execute(
            """
            SELECT user_id, points, level, streak_days, last_review_date, updated_at
            FROM revision.gamification_users
            WHERE user_id=%s
            """,
            (user_id,),
        )
        g = cur.fetchone()
        if g is None:
            return None
        if isinstance(g, dict):
            return g
        return {
            "user_id": g[0],
            "points": g[1],
            "level": g[2],
            "streak_days": g[3],
            "last_review_date": g[4],
            "updated_at": g[5],
        }