from typing import Any, Dict
from datetime import datetime
from zoneinfo import ZoneInfo
from core.srs_progress_repo import SrsProgressRepo


UTC = ZoneInfo("UTC")
PARIS_TZ = ZoneInfo("Europe/Paris")

def _points_for_quality(q: int) -> int:
    if q >= 5:
        return 3
    if q == 4:
        return 2
    if q == 3:
        return 1
    return 0

class SrsProgressService:
    def __init__(self, conn):
        self.conn = conn

    def today(self, user_id: int, goal: int, now_utc: datetime) -> Dict[str, Any]:
        goal = int(goal)
        if goal < 1:
            goal = 1
        if goal > 200:
            goal = 200

        with self.conn.cursor() as cur:
            start_utc, end_utc = SrsProgressRepo.get_today_window_utc(now_utc)

            reviewed_today = SrsProgressRepo.count_reviews_in_window(cur, user_id, start_utc, end_utc)
            avg_quality_today = SrsProgressRepo.avg_quality_in_window(cur, user_id, start_utc, end_utc)

            qualities = SrsProgressRepo.list_qualities_in_window(cur, user_id, start_utc, end_utc)
            points_today = sum(_points_for_quality(q) for q in qualities)

            due_remaining = SrsProgressRepo.due_remaining(cur, user_id)

            remaining_to_goal = goal - reviewed_today
            if remaining_to_goal < 0:
                remaining_to_goal = 0

            date_paris = now_utc.astimezone(PARIS_TZ).date()

            g = SrsProgressRepo.get_gamification_profile(cur, user_id)
            streak_days = int(g["streak_days"]) if g and g.get("streak_days") is not None else None
            last_review_date = g.get("last_review_date") if g else None

            return {
                "user_id": user_id,
                "date_paris": date_paris,
                "reviewed_today": int(reviewed_today),
                "avg_quality_today": float(avg_quality_today),
                "points_today": int(points_today),
                "due_remaining": int(due_remaining),
                "goal": int(goal),
                "remaining_to_goal": int(remaining_to_goal),
                "streak_days": streak_days,
                "last_review_date": last_review_date,
            }