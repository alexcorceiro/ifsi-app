from typing import Any, Dict
from core.gamification_repo import GamificationRepo


class GamificationService:
    def __init__(self, conn):
        self.conn = conn

    def get_me(self, user_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            if not GamificationRepo.is_enabled(cur):
                return {
                    "user_id": user_id,
                    "points": 0,
                    "level": 1,
                    "streak_days": 0,
                    "last_review_date": None,
                    "updated_at": None,
                    "badges": [],
                }

            GamificationRepo.ensure_user(cur, user_id)
            profile = GamificationRepo.get_profile(cur, user_id)
            if profile is None:
                profile = {
                    "user_id": user_id,
                    "points": 0,
                    "level": 1,
                    "streak_days": 0,
                    "last_review_date": None,
                    "updated_at": None,
                }

            badges = GamificationRepo.list_user_badges(cur, user_id, limit=50)

            return {
                "user_id": int(profile["user_id"]),
                "points": int(profile["points"]),
                "level": int(profile["level"]),
                "streak_days": int(profile.get("streak_days") or 0),
                "last_review_date": profile.get("last_review_date"),
                "updated_at": profile.get("updated_at"),
                "badges": badges,
            }

    def leaderboard(self, limit: int = 20) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            if not GamificationRepo.is_enabled(cur):
                return {"items": [], "total": 0}

            limit = int(limit)
            if limit < 1:
                limit = 1
            if limit > 100:
                limit = 100

            items = GamificationRepo.leaderboard(cur, limit=limit)
            return {"items": items, "total": len(items)}
            