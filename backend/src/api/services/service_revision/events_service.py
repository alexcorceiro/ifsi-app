from __future__ import annotations
from typing import Any, Dict, List, Optional

from core.events_repo import EventsRepo


class EventsService:
   
    DEFAULT_UI_EVENTS = [
        "srs_reviewed",
        "srs_reviewed_bulk",
        "srs_day_completed",
        "badge_unlocked",        
        "flashcard_revealed",
    ]

    def __init__(self, conn):
        self.conn = conn

    def my_events(self, user_id: int, limit: int = 50, ui_only: bool = True) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            names = self.DEFAULT_UI_EVENTS if ui_only else None
            items = EventsRepo.list_my_events(cur, user_id=user_id, limit=limit, names=names)
            return {"items": items, "total": len(items)}