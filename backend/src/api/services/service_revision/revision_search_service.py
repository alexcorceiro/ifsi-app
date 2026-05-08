from typing import Any, Dict, List, Optional
from core.revision_repo import RevisionRepo


class RevisionSearchService:
    def __init__(self, conn):
        self.conn = conn
    def search_revision(
        self,
        *,
        user_id: int,
        q: str,
        tags: Optional[List[str]] = None,
        status: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0,
        sort: str = "rank",
        order: str = "desc",
        favorite_only: bool = False,
    ) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            total, hits = RevisionRepo.search_revision(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                status=status,
                target_type=target_type,
                target_id=target_id,
                limit=limit,
                offset=offset,
                sort=sort,
                order=order,
                favorite_only=favorite_only,
            )

        return {
            "q": q,
            "tags": tags or [],
            "status": status,
            "target_type": target_type,
            "target_id": target_id,
            "sort": sort,
            "order": order,
            "favorite_only": bool(favorite_only),
            "limit": limit,
            "offset": offset,
            "total": total,
            "items": hits,
        }


    def search_revision_grouped(
        self,
        *,
        user_id: int,
        q: str,
        tags: Optional[List[str]] = None,
        status: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0,
        per_sheet_limit: int = 3,
        sort: str = "rank",
        order: str = "desc",
        favorite_only: bool = False,
    ) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            total_sheets, sheets = RevisionRepo.search_revision_grouped(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                status=status,
                target_type=target_type,
                target_id=target_id,
                limit=limit,
                offset=offset,
                per_sheet_limit=per_sheet_limit,
                sort=sort,
                order=order,
                favorite_only=favorite_only,
            )

        return {
            "q": q,
            "tags": tags or [],
            "status": status,
            "target_type": target_type,
            "target_id": target_id,
            "sort": sort,
            "order": order,
            "favorite_only": bool(favorite_only),
            "limit": limit,
            "offset": offset,
            "per_sheet_limit": per_sheet_limit,
            "total_sheets": total_sheets,
            "sheets": sheets,
        }
    
    def get_search_scope(
        self,
        *,
        user_id: int,
        q: str,
        tags: Optional[List[str]] = None,
        status: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        top_tags_limit: int = 20,
        mode: str = "strict",
        favorite_only: bool = False,
    ) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            data = RevisionRepo.get_search_scope_v2(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                status=status,
                target_type=target_type,
                target_id=target_id,
                top_tags_limit=top_tags_limit,
                mode=mode,
                favorite_only=favorite_only,
            )

        return {
            "mode": mode,
            "q": q,
            "tags": tags or [],
            "status": status,
            "target_type": target_type,
            "target_id": target_id,
            "favorite_only": bool(favorite_only),
            "total_sheets": int(data.get("total_sheets") or 0),
            "total_items": int(data.get("total_items") or 0),
            "counts_by_status": data.get("counts_by_status") or [],
            "counts_by_target_type": data.get("counts_by_target_type") or [],
            "top_tags": data.get("top_tags") or [],
        }
    
    def get_favorites_scope(self, *, user_id: int, top_tags_limit: int = 20, mode: str = "strict") -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            data = RevisionRepo.get_search_scope_v2(
                cur,
                user_id=user_id,
                q="",
                tags=None,
                status=None,
                target_type=None,
                target_id=None,
                top_tags_limit=top_tags_limit,
                mode=mode,
                favorite_only=True,
            )

        return {
            "mode": mode,
            "q": "",
            "tags": [],
            "status": None,
            "target_type": None,
            "target_id": None,
            "favorite_only": True,
            "total_sheets": int(data.get("total_sheets") or 0),
            "total_items": int(data.get("total_items") or 0),
            "counts_by_status": data.get("counts_by_status") or [],
            "counts_by_target_type": data.get("counts_by_target_type") or [],
            "top_tags": data.get("top_tags") or [],
        }