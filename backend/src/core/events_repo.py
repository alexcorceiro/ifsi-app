from __future__ import annotations
from typing import Any, Dict, List, Optional


class EventsRepo:
    @staticmethod
    def is_enabled(cur) -> bool:
        cur.execute("SELECT to_regclass('analytics.events') AS t;")
        row = cur.fetchone()
        t = row["t"] if isinstance(row, dict) else row[0]
        return t is not None

    @staticmethod
    def list_my_events(cur, user_id: int, limit: int = 50, names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
      
        if not EventsRepo.is_enabled(cur):
            return []

        limit = int(limit)
        if limit < 1:
            limit = 1
        if limit > 200:
            limit = 200

        if names:
            cur.execute(
                """
                SELECT id, event_name, event_props, context, created_at
                FROM analytics.events
                WHERE user_id=%s AND event_name = ANY(%s)
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (user_id, names, limit),
            )
        else:
            cur.execute(
                """
                SELECT id, event_name, event_props, context, created_at
                FROM analytics.events
                WHERE user_id=%s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (user_id, limit),
            )

        rows = cur.fetchall() or []
        if not rows:
            return []
        if isinstance(rows[0], dict):
            return rows

        out: List[Dict[str, Any]] = []
        for r in rows:
            out.append({
                "id": r[0],
                "event_name": r[1],
                "event_props": r[2],
                "context": r[3],
                "created_at": r[4],
            })
        return out