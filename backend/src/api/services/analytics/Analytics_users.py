from typing import Any, Dict
from core.Analytics_repo import AnalyticsRepo

class AnalyticsService:
    def __init__(self, conn):
        self.conn = conn

    def analytics_overview(self, *, user_id: int) -> dict:
        with self.conn.cursor() as cur:
            return AnalyticsRepo.analytics_overview(cur, user_id=user_id)
        
    def analytics_activity(self, *, user_id: int, days: int = 30) -> dict:
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_activity(cur, user_id=user_id, days=days)
            return {
                "days": days,
                "items": items
            }
    def anslytics_tags(self, *, user_id: int, limit: int = 20) -> dict:
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_tags(cur, user_id=user_id, limit=limit)
            return {
                "limit": limit,
                "items": items
            }
    
    def analytics_targets(self, * , user_id: int, limit: int = 20) -> dict:
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_targets(cur, user_id=user_id, limit=limit)
            return {
                "limit": limit,
                "items": items
            }
        
    def analytics_streak(self, *, user_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            return AnalyticsRepo.analytics_streak(cur, user_id=user_id)

    def analytics_funnel(self, *, user_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            return AnalyticsRepo.analytics_funnel(cur, user_id=user_id)

    def analytics_heatmap(self, *, user_id: int, days: int = 84) -> Dict[str, Any]:
        days = max(7, min(int(days), 365))
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_heatmap(cur, user_id=user_id, days=days)
        return {
            "days": days,
            "items": items,
        }

    def recommendations(self, *, user_id: int, limit: int = 12) -> Dict[str, Any]:
        limit = max(1, min(int(limit), 50))
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.recommendations(cur, user_id=user_id, limit=limit)
        return {
            "limit": limit,
            "items": items,
        }

    def analytics_weak_topics(self, *, user_id: int, limit: int = 10):
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_weak_topics(cur, user_id=user_id, limit=limit)
        return {
            "limit": limit,
            "items": items,
        }

    def analytics_learning_pattern(self, *, user_id: int):
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_learning_pattern(cur, user_id=user_id)
        return {
            "items": items,
        }

    def analytics_predicted_mastery(self, *, user_id: int, limit: int = 10):
        with self.conn.cursor() as cur:
            items = AnalyticsRepo.analytics_predicted_mastery(cur, user_id=user_id, limit=limit)
        return {
            "limit": limit,
            "items": items,
        }