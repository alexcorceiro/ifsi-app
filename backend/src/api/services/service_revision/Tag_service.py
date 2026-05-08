from __future__ import annotations
from typing import Any, Dict, Optional, List
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from core.Tags_repo import TagsRepo

class TagService:
    def __init__(self, conn):
        self.conn = conn

    def list_tags(
        self,
        *,
        user_id: int,
        q: str = "",
        limit: int = 20,
        offset: int = 0,
        favorite_only: bool = False,
    ) -> dict:
        with self.conn.cursor() as cur:
            total, items = TagsRepo.list_tags(
                cur,
                user_id=user_id,
                q=q,
                limit=limit,
                offset=offset,
                favorite_only=favorite_only,
            )

        return {
            "q": q,
            "limit": limit,
            "offset": offset,
            "favorite_only": bool(favorite_only),
            "total": total,
            "items": items,
        }

    def get_tags_stats(
        self,
        *,
        user_id: int,
        favorite_only: bool = False,
        top_limit: int = 10,
    ) -> dict:
        with self.conn.cursor() as cur:
            data = TagsRepo.get_tags_stats(
                cur,
                user_id=user_id,
                favorite_only=favorite_only,
                top_limit=top_limit,
            )

        return {
            "favorite_only": bool(favorite_only),
            "total_distinct_tags": data["total_distinct_tags"],
            "total_tag_assignments": data["total_tag_assignments"],
            "top_tags": data["top_tags"],
        }
    
    def rename_tag(self, *, old_tag: str, new_tag: str) -> dict:
        with self.conn.cursor() as cur:
            row = TagsRepo.rename_tag(cur, old_tag=old_tag, new_tag=new_tag)

        return {
            "old_tag": old_tag,
            "new_tag": new_tag,
            "sheet_id": int(row["id"]),
            "tags": list(row.get("tags") or []),
        }
    
    def merge_tags(self, *, source_tag: str, target_tag: str) -> dict:
        with self.conn.cursor() as cur:
            result = TagsRepo.merge_tags(cur, source_tag=source_tag, target_tag=target_tag)

        return {
            "source_tag": source_tag,
            "target_tag": target_tag,
            "affected_sheets": result["affected_sheets"]
        }
    
    def remove_tag(self, *, tag: str) -> dict:
        with self.conn.cursor() as cur:
            result = TagsRepo.remove_tag(cur, tag=tag)

        return {
            "tag": tag,
            "affected_sheets": result["affected_sheets"]
        }
        
    def suggest_tags(
        self,
        *,
        user_id: int,
        q: str,
        limit: int = 10,
        favorite_only: bool = False,
    ) -> dict:
        with self.conn.cursor() as cur:
            items = TagsRepo.suggest_tags(
                cur,
                user_id=user_id,
                q=q,
                limit=limit,
                favorite_only=favorite_only,
            )

        return {
            "q": q,
            "limit": limit,
            "favorite_only": bool(favorite_only),
            "items": items,
    }