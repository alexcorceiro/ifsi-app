from __future__ import annotations
from typing import Any, Dict, List, Optional
from core.revision_collection_repo import RevisionColRepo

class RevisionColService:
    def __init__(self, conn):
        self.conn = conn

    @staticmethod
    def _validate_collection_type(collection_type: str) -> str:
        collection_type = (collection_type or "custom").strip().lower()
        allowed = {
            "custom",
            "exam_prep",
            "review_playlist",
            "clinical_stage",
            "semester_revision",
        }
        if collection_type not in allowed:
            raise ValueError("collection_type invalide")
        return collection_type
    
    @staticmethod
    def _validate_priority(priority: int) -> int:
        priority = int(priority)
        if priority < 1 or priority > 5:
            raise ValueError("priority invalide")
        return priority

    @staticmethod
    def _validate_estimated_duration(estimated_duration_minutes):
        if estimated_duration_minutes is None:
            return None
        estimated_duration_minutes = int(estimated_duration_minutes)
        if estimated_duration_minutes < 0:
            raise ValueError("estimated_duration_minutes invalide")
        return estimated_duration_minutes

    @staticmethod
    def _validate_progress_percent(progress_percent: int) -> int:
        progress_percent = int(progress_percent)
        if progress_percent < 0 or progress_percent > 100:
            raise ValueError("progress_percent invalide")
        return progress_percent
    

    def create_collection(
        self,
        *,
        user_id: int,
        name: str,
        description: Optional[str],
        collection_type: str = "custom",
        goal: Optional[str] = None,
        session_label: Optional[str] = None,
        exam_date=None,
        priority: int = 3,
        estimated_duration_minutes: Optional[int] = None,
    ) -> dict:
        name = (name or "").strip()
        if not name:
            raise ValueError("name requis")

        collection_type = self._validate_collection_type(collection_type)
        goal = (goal or "").strip() or None
        session_label = (session_label or "").strip() or None
        priority = self._validate_priority(priority)
        estimated_duration_minutes = self._validate_estimated_duration(estimated_duration_minutes)

        with self.conn.cursor() as cur:
            return RevisionColRepo.create_collection(
                cur,
                user_id=user_id,
                name=name,
                description=description,
                collection_type=collection_type,
                goal=goal,
                session_label=session_label,
                exam_date=exam_date,
                priority=priority,
                estimated_duration_minutes=estimated_duration_minutes,
            )

    def list_collections(
        self,
        *,
        user_id: int,
        include_archived: bool = False,
        collection_type: Optional[str] = None,
    ) -> dict:
        if collection_type is not None:
            collection_type = self._validate_collection_type(collection_type)

        with self.conn.cursor() as cur:
            total, items = RevisionColRepo.list_collections(
                cur,
                user_id=user_id,
                include_archived=include_archived,
                collection_type=collection_type,
            )
        return {
            "total": total,
            "items": items,
        }

    def get_collection(
        self,
        *,
        user_id: int,
        collection_id: int,
    ) -> dict:
        with self.conn.cursor() as cur:
            collection = RevisionColRepo.get_collection(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            )
            if collection is None:
                raise ValueError("collection not found")

            total_items = RevisionColRepo.count_collection_items(
                cur,
                collection_id=collection_id,
            )
            items = RevisionColRepo.get_collection_items(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            )

        return {
            **collection,
            "total_items": total_items,
            "items": items,
        }

    def patch_collection(
        self,
        *,
        user_id: int,
        collection_id: int,
        payload: dict,
    ) -> dict:
        current = self.get_collection(user_id=user_id, collection_id=collection_id)

        name = (payload.get("name", current["name"]) or "").strip()
        description = payload.get("description", current.get("description"))
        collection_type = payload.get("collection_type", current["collection_type"])
        goal = payload.get("goal", current.get("goal"))
        session_label = payload.get("session_label", current.get("session_label"))
        exam_date = payload.get("exam_date", current.get("exam_date"))
        is_archived = payload.get("is_archived", current.get("is_archived", False))
        priority = payload.get("priority", current.get("priority", 3))
        estimated_duration_minutes = payload.get(
            "estimated_duration_minutes",
            current.get("estimated_duration_minutes"),
        )
        progress_percent = payload.get("progress_percent", current.get("progress_percent", 0))
        last_studied_at = payload.get("last_studied_at", current.get("last_studied_at"))

        if not name:
            raise ValueError("name requis")

        collection_type = self._validate_collection_type(collection_type)
        goal = (goal or "").strip() or None
        session_label = (session_label or "").strip() or None
        is_archived = bool(is_archived)
        priority = self._validate_priority(priority)
        estimated_duration_minutes = self._validate_estimated_duration(estimated_duration_minutes)
        progress_percent = self._validate_progress_percent(progress_percent)

        with self.conn.cursor() as cur:
            row = RevisionColRepo.update_collection(
                cur,
                user_id=user_id,
                collection_id=collection_id,
                name=name,
                description=description,
                collection_type=collection_type,
                goal=goal,
                session_label=session_label,
                exam_date=exam_date,
                is_archived=is_archived,
                priority=priority,
                estimated_duration_minutes=estimated_duration_minutes,
                progress_percent=progress_percent,
                last_studied_at=last_studied_at,
            )

        if row is None:
            raise ValueError("collection not found")
        return row

    def delete_collection(
        self,
        *,
        user_id: int,
        collection_id: int,
    ) -> dict:
        with self.conn.cursor() as cur:
            deleted = RevisionColRepo.delete_collection(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            )

        if deleted <= 0:
            raise ValueError("collection not found")
        return {"deleted": True} 

    def add_collection_item(
        self,
        *,
        user_id: int,
        collection_id: int,
        sheet_id: int,
        position: int = 0,
    ) -> dict:
        position = int(position or 0)

        with self.conn.cursor() as cur:
            if not RevisionColRepo.collection_exists_for_user(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            ):
                raise ValueError("collection not found")

            row = RevisionColRepo.add_collection_item(
                cur,
                collection_id=collection_id,
                sheet_id=sheet_id,
                position=position,
            )
        return row

    def remove_collection_item(
        self,
        *,
        user_id: int,
        collection_id: int,
        sheet_id: int,
    ) -> dict:
        with self.conn.cursor() as cur:
            if not RevisionColRepo.collection_exists_for_user(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            ):
                raise ValueError("collection not found")

            deleted = RevisionColRepo.remove_collection_item(
                cur,
                collection_id=collection_id,
                sheet_id=sheet_id,
            )

        if deleted <= 0:
            raise ValueError("collection item not found")
        return {"deleted": True}
    
    @staticmethod
    def _validate_group_by(group_by: str) -> str:
        group_by = (group_by or "target").strip().lower()
        allowed = {"target", "tag", "status"}
        if group_by not in allowed:
            raise ValueError("group_by invalide")
        return group_by

    def library_favorites_grouped(
        self,
        *,
        user_id: int,
        q: str = "",
        tags=None,
        target_type=None,
        target_id=None,
        sort="created_at",
        order="desc",
        group_by="target",
        limit=20,
        offset=0,
    ) -> dict:
        group_by = self._validate_group_by(group_by)

        with self.conn.cursor() as cur:
            total_groups, groups = RevisionColRepo.library_favorites_grouped(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                target_type=target_type,
                target_id=target_id,
                sort=sort,
                order=order,
                group_by=group_by,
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
            "group_by": group_by,
            "limit": limit,
            "offset": offset,
            "total_groups": total_groups,
            "groups": groups,
        }
    
    def library_published_grouped(
        self,
        *,
        user_id: int,
        q: str = "",
        tags=None,
        target_type=None,
        target_id=None,
        sort="published_at",
        order="desc",
        group_by="target",
        limit=20,
        offset=0,
    ) -> dict:
        group_by = self._validate_group_by(group_by)

        with self.conn.cursor() as cur:
            total_groups, groups = RevisionColRepo.library_published_grouped(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                target_type=target_type,
                target_id=target_id,
                sort=sort,
                order=order,
                group_by=group_by,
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
            "group_by": group_by,
            "limit": limit,
            "offset": offset,
            "total_groups": total_groups,
            "groups": groups,
        }
    
    def library_recent_grouped(
        self,
        *,
        user_id: int,
        q: str = "",
        tags=None,
        target_type=None,
        target_id=None,
        sort="viewed_at",
        order="desc",
        group_by="target",
        limit=20,
        offset=0,
    ) -> dict:
        group_by = self._validate_group_by(group_by)

        with self.conn.cursor() as cur:
            total_groups, groups = RevisionColRepo.library_recent_grouped(
                cur,
                user_id=user_id,
                q=q,
                tags=tags,
                target_type=target_type,
                target_id=target_id,
                sort=sort,
                order=order,
                group_by=group_by,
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
            "group_by": group_by,
            "limit": limit,
            "offset": offset,
            "total_groups": total_groups,
            "groups": groups,
        }
    
    def get_collection_overview(
        self,
        *,
        user_id: int,
        collection_id: int,
    ) -> dict:
        with self.conn.cursor() as cur:
            return RevisionColRepo.get_collection_overview(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            )
        
    def duplicate_collection(
    self,
    *,
    user_id: int,
    collection_id: int,
    ) -> dict:
        with self.conn.cursor() as cur:
            return RevisionColRepo.duplicate_collection(
                cur,
                user_id=user_id,
                collection_id=collection_id,
            )