from __future__ import annotations
from typing import Any, Dict
from datetime import datetime, timezone

from core.srs_session_repo import SrsSessionRepo


def _points_for_quality(q: int) -> int:
    if q >= 5:
        return 3
    if q == 4:
        return 2
    if q == 3:
        return 1
    return 0


class SrsSessionSummaryService:
    def __init__(self, conn):
        self.conn = conn

    def get_summary(self, user_id: int, session_id) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            base = SrsSessionRepo.get_summary_base(cur, session_id, user_id)
            if base is None:
                raise ValueError("session introuvable")

            stats = SrsSessionRepo.get_summary_stats(cur, session_id, user_id)

            created_at = base["created_at"]
            completed_at = base.get("completed_at")

            duration_seconds = None
            if completed_at:
                duration_seconds = int((completed_at - created_at).total_seconds())

            dist = stats["quality_dist"]
            points = 0
            for k, v in dist.items():
                points += _points_for_quality(int(k)) * int(v)

            return {
                "session_id": base["id"],
                "status": base["status"],
                "created_at": created_at,
                "completed_at": completed_at,
                "duration_seconds": duration_seconds,
                "total": int(stats["total"]),
                "reviewed": int(stats["reviewed"]),
                "avg_quality": float(stats["avg_quality"]),
                "quality_dist": dist,
                "points_earned": int(points),
            }