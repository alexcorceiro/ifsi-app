from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from core.revision_repo import RevisionRepo
from core.revision_srs_repo import RevisionSrsRepo
from core.gamification_repo import GamificationRepo
from core.revision_fav_repo import RevisionFavRepo
from datetime import datetime, timezone

class RevisionFavService:
    def __init__(self, conn):
        self.conn = conn
    def library_favorites(
        self,
        *,
        user_id: int,
        q: str = "",
        tags: Optional[List[str]] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        sort: str = "created_at",
        order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            total, items = RevisionFavRepo.library_favorites_list(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                target_type=target_type,
                target_id=target_id,
                sort=sort,
                order=order,
                limit=limit,
                offset=offset,
            )

        return {
            "q": q,
            "tags": tags or [],
            "target_type": target_type,
            "target_id": target_id,
            "sort": sort,
            "order": order,
            "limit": limit,
            "offset": offset,
            "total": total,
            "items": items,
        }
    
    def library_published(
        self,
        *,
        user_id: int,
        q: str = "",
        tags: Optional[List[str]] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        sort: str = "published_at",
        order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            total, items = RevisionFavRepo.library_published_list(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                target_type=target_type,
                target_id=target_id,
                sort=sort,
                order=order,
                limit=limit,
                offset=offset,
            )

        return {
            "q": q,
            "tags": tags or [],
            "target_type": target_type,
            "target_id": target_id,
            "sort": sort,
            "order": order,
            "limit": limit,
            "offset": offset,
            "total": total,
            "items": items,
        }
    
    def library_overview(
        self,
        *,
        user_id: int,
        latest_limit: int = 5,
        tags_limit: int = 8,
    ) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            return RevisionFavRepo.library_overview(
                cur,
                user_id=user_id,
                latest_limit=latest_limit,
                tags_limit=tags_limit,
            )
        
    def add_sheet_view(self, *, user_id: int, sheet_id: int) -> dict:
        with self.conn.cursor() as cur:
            if not RevisionFavRepo.sheet_exists(cur, sheet_id=sheet_id):
                raise ValueError("sheet not found")

            row = RevisionFavRepo.sheet_view_upsert(
                cur,
                user_id=user_id,
                sheet_id=sheet_id,
            )

        return {
            "sheet_id": int(row["sheet_id"]),
            "viewed_at": row["viewed_at"],
        }
    
    def library_recent(
        self,
        *,
        user_id: int,
        q: str = "",
        tags=None,
        target_type=None,
        target_id=None,
        sort="viewed_at",
        order="desc",
        limit=20,
        offset=0,
    ) -> dict:
        with self.conn.cursor() as cur:
            total, items = RevisionFavRepo.library_recent_list(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                target_type=target_type,
                target_id=target_id,
                sort=sort,
                order=order,
                limit=limit,
                offset=offset,
            )

        return {
            "q": q,
            "tags": tags or [],
            "target_type": target_type,
            "target_id": target_id,
            "sort": sort,
            "order": order,
            "limit": limit,
            "offset": offset,
            "total": total,
            "items": items,
        }
    
    @staticmethod
    def _validate_library_preferences(
        *,
        default_sort: str,
        default_order: str,
        default_view_mode: str,
    ) -> None:
        allowed_sort = {"updated_at", "created_at", "title", "viewed_at", "published_at"}
        allowed_order = {"asc", "desc"}
        allowed_view_mode = {"list", "grouped"}

        if default_sort not in allowed_sort:
            raise ValueError("default_sort invalide")

        if default_order not in allowed_order:
            raise ValueError("default_order invalide")

        if default_view_mode not in allowed_view_mode:
            raise ValueError("default_view_mode invalide")

    def get_library_preferences(self, *, user_id: int) -> dict:
        with self.conn.cursor() as cur:
            return RevisionFavRepo.get_library_preferences(cur, user_id=user_id)

    def update_library_preferences(
        self,
        *,
        user_id: int,
        default_sort: str,
        default_order: str,
        default_view_mode: str,
        last_filters: dict,
    ) -> dict:
        default_sort = (default_sort or "").strip().lower()
        default_order = (default_order or "").strip().lower()
        default_view_mode = (default_view_mode or "").strip().lower()

        self._validate_library_preferences(
            default_sort=default_sort,
            default_order=default_order,
            default_view_mode=default_view_mode,
        )

        with self.conn.cursor() as cur:
            return RevisionFavRepo.upsert_library_preferences(
                cur,
                user_id=user_id,
                default_sort=default_sort,
                default_order=default_order,
                default_view_mode=default_view_mode,
                last_filters=last_filters or {},
            )
        
    @staticmethod
    def _validate_saved_view(
        *, scope: str, sort: str, order_dir: str, view_mode: str,
    ) -> None:
        allowed_scope = {"all", "favorites","published","recent"}
        allowed_sort = {"updated_at", "created_at", "title","viewed_at","published_at"}
        allowed_order = {"asc", "desc"}
        allowed_view_mode = {"list", "grouped"}

        if scope not in allowed_scope:
            raise ValueError("scope invalide")
        if sort not in allowed_sort:
            raise ValueError("sort invalide")
        if order_dir not in allowed_order:
            raise ValueError("order invalide")
        if view_mode not in allowed_view_mode:
            raise ValueError("view_mode invalide") 
        
    def create_saved_library_view(
        self,
        *,
        user_id: int,
        name: str,
        scope: str,
        filters_json: dict,
        sort: str,
        order_dir: str,
        view_mode: str,
    ) -> dict:
        scope = (scope or "").strip().lower()
        sort = (sort or "").strip().lower()
        order_dir = (order_dir or "").strip().lower()
        view_mode = (view_mode or "").strip().lower()
        name = (name or "").strip()

        if not name:
            raise ValueError("name requis")

        self._validate_saved_view(
            scope=scope,
            sort=sort,
            order_dir=order_dir,
            view_mode=view_mode,
        )

        with self.conn.cursor() as cur:
            return RevisionFavRepo.create_saved_library_view(
                cur,
                user_id=user_id,
                name=name,
                scope=scope,
                filters_json=filters_json or {},
                sort=sort,
                order_dir=order_dir,
                view_mode=view_mode,
            )

    def list_saved_library_views(self, *, user_id: int) -> dict:
        with self.conn.cursor() as cur:
            total, items = RevisionFavRepo.list_saved_library_views(
                cur,
                user_id=user_id,
            )
        return {
            "total": total,
            "items": items,
        }

    def get_saved_library_view(self, *, user_id: int, view_id: int) -> dict:
        with self.conn.cursor() as cur:
            row = RevisionFavRepo.get_saved_library_view(
                cur,
                user_id=user_id,
                view_id=view_id,
            )
        if row is None:
            raise ValueError("saved view not found")
        return row

    def patch_saved_library_view(
        self,
        *,
        user_id: int,
        view_id: int,
        payload: dict,
    ) -> dict:
        current = self.get_saved_library_view(user_id=user_id, view_id=view_id)

        name = (payload.get("name", current["name"]) or "").strip()
        scope = (payload.get("scope", current["scope"]) or "").strip().lower()
        sort = (payload.get("sort", current["sort"]) or "").strip().lower()
        order_dir = (payload.get("order_dir", current["order_dir"]) or "").strip().lower()
        view_mode = (payload.get("view_mode", current["view_mode"]) or "").strip().lower()
        filters_json = payload.get("filters_json", current["filters_json"]) or {}

        if not name:
            raise ValueError("name requis")

        self._validate_saved_view(
            scope=scope,
            sort=sort,
            order_dir=order_dir,
            view_mode=view_mode,
        )

        with self.conn.cursor() as cur:
            row = RevisionFavRepo.update_saved_library_view(
                cur,
                user_id=user_id,
                view_id=view_id,
                name=name,
                scope=scope,
                filters_json=filters_json,
                sort=sort,
                order_dir=order_dir,
                view_mode=view_mode,
            )

        if row is None:
            raise ValueError("saved view not found")
        return row

    def delete_saved_library_view(self, *, user_id: int, view_id: int) -> dict:
        with self.conn.cursor() as cur:
            deleted = RevisionFavRepo.delete_saved_library_view(
                cur,
                user_id=user_id,
                view_id=view_id,
            )

        if deleted <= 0:
            raise ValueError("saved view not found")

        return {"deleted": True}
    
    def related_recently_viewed(
        self,
        *,
        user_id: int,
        sheet_id: int,
        limit: int = 10,
        offset: int = 0,
    ) -> dict:
        with self.conn.cursor() as cur:
            source = RevisionFavRepo.get_sheet_context(cur, sheet_id=sheet_id)
            if source is None:
                raise ValueError("sheet not found")

            total, items = RevisionFavRepo.related_recently_viewed_list(
                cur,
                user_id=user_id,
                sheet_id=sheet_id,
                limit=limit,
                offset=offset,
            )

        return {
            "source_sheet_id": sheet_id,
            "total": total,
            "items": items,
        }
