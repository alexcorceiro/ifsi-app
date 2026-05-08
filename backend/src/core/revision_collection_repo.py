from __future__ import annotations
from psycopg2.extras import Json
from typing import Any, Dict, List, Optional, Tuple

from core.revision_fav_repo import RevisionFavRepo

def _fetchone_dict(cur):
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return dict(zip(cols, row))


def _fetchall_dict(cur) -> List[Dict[str, Any]]:
    rows = cur.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]

class RevisionColRepo:

    @staticmethod
    def create_collection(
        cur,
        *,
        user_id: int,
        name: str,
        description: Optional[str],
        collection_type: str,
        goal: Optional[str],
        session_label: Optional[str],
        exam_date,
        priority: int,
        estimated_duration_minutes: Optional[int],
    ) -> Dict[str, Any]:
        cur.execute(
            """
            INSERT INTO revision.collections (
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s, 0, NULL, NOW(), NOW())
            RETURNING
                id,
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            """,
            (
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                priority,
                estimated_duration_minutes,
            ),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def list_collections(
        cur,
        *,
        user_id: int,
        include_archived: bool = False,
        collection_type: Optional[str] = None,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        where_parts = ["user_id = %s"]
        params: List[Any] = [user_id]

        if not include_archived:
            where_parts.append("is_archived = FALSE")

        if collection_type is not None:
            where_parts.append("collection_type = %s")
            params.append(collection_type)

        where_sql = " AND ".join(where_parts)

        cur.execute(
            f"""
            SELECT COUNT(*)::int
            FROM revision.collections
            WHERE {where_sql}
            """,
            tuple(params),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            f"""
            SELECT
                id,
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            FROM revision.collections
            WHERE {where_sql}
            ORDER BY
                priority ASC,
                updated_at DESC,
                id DESC
            """,
            tuple(params),
        )
        return total, _fetchall_dict(cur)

    @staticmethod
    def get_collection(
        cur,
        *,
        user_id: int,
        collection_id: int,
    ) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            FROM revision.collections
            WHERE user_id = %s
              AND id = %s
            """,
            (user_id, collection_id),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def count_collection_items(
        cur,
        *,
        collection_id: int,
    ) -> int:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.collection_items
            WHERE collection_id = %s
            """,
            (collection_id,),
        )
        return int(cur.fetchone()[0] or 0)

    @staticmethod
    def get_collection_items(
        cur,
        *,
        user_id: int,
        collection_id: int,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                s.id AS sheet_id,
                s.title,
                s.status,
                s.target_type,
                s.target_id,
                s.updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                COALESCE(f.sheet_id IS NOT NULL, FALSE) AS is_favorite,
                ci.position,
                ci.created_at AS added_at
            FROM revision.collection_items ci
            JOIN revision.revision_sheets s ON s.id = ci.sheet_id
            LEFT JOIN revision.user_favorites f
              ON f.sheet_id = s.id AND f.user_id = %s
            WHERE ci.collection_id = %s
            ORDER BY ci.position ASC, ci.created_at DESC, s.id DESC
            """,
            (user_id, collection_id),
        )
        rows = _fetchall_dict(cur)
        for row in rows:
            row["tags"] = list(row.get("tags") or [])
            row["is_favorite"] = bool(row.get("is_favorite") or False)
        return rows

    @staticmethod
    def update_collection(
        cur,
        *,
        user_id: int,
        collection_id: int,
        name: str,
        description: Optional[str],
        collection_type: str,
        goal: Optional[str],
        session_label: Optional[str],
        exam_date,
        is_archived: bool,
        priority: int,
        estimated_duration_minutes: Optional[int],
        progress_percent: int,
        last_studied_at,
    ) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            UPDATE revision.collections
            SET
                name = %s,
                description = %s,
                collection_type = %s,
                goal = %s,
                session_label = %s,
                exam_date = %s,
                is_archived = %s,
                priority = %s,
                estimated_duration_minutes = %s,
                progress_percent = %s,
                last_studied_at = %s,
                updated_at = NOW()
            WHERE user_id = %s
              AND id = %s
            RETURNING
                id,
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            """,
            (
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                user_id,
                collection_id,
            ),
        )
        return _fetchone_dict(cur)
    
    @staticmethod
    def delete_collection(
        cur,
        *,
        user_id: int,
        collection_id: int,
    ) -> int:
        cur.execute(
            """
            DELETE FROM revision.collections
            WHERE user_id = %s
              AND id = %s
            """,
            (user_id, collection_id),
        )
        return cur.rowcount or 0
    
    @staticmethod
    def collection_exists_for_user(
        cur,
        *,
        user_id: int,
        collection_id: int,
    ) -> bool:
        cur.execute(
            """
            SELECT 1
            FROM revision.collections
            WHERE user_id = %s
              AND id = %s
            """,
            (user_id, collection_id),
        )
        return cur.fetchone() is not None
    
    @staticmethod
    def add_collection_item(cur, *, collection_id: int, sheet_id: int,
                            position: int) -> Dict[str, Any]:
        cur.execute("""
            INSERT INTO revision.collection_items (
                collection_id,
                sheet_id,
                position,
                created_at
            )
            VALUES (%s, %s, %s, NOW())
            ON CONFLICT (collection_id, sheet_id)
            DO UPDATE SET
                position = EXCLUDED.position
            RETURNING
                collection_id,
                sheet_id,
                position
            """,(collection_id, sheet_id, position))
        return _fetchone_dict(cur)
    
    @staticmethod
    def remove_collection_item(
        cur,
        *,
        collection_id: int,
        sheet_id: int,
    ) -> int:
        cur.execute(
            """
            DELETE FROM revision.collection_items
            WHERE collection_id = %s
              AND sheet_id = %s
            """,
            (collection_id, sheet_id),
        )
        return cur.rowcount or 0
    
    @staticmethod
    def _group_items(items: List[Dict[str, Any]],  * , group_by: str) -> List[Dict[str, Any]]:
        grouped: Dict[str, Dict[str, Any]] = {}

        for item in items:
            if group_by == "status":
                key = str(item.get("status") or "")
                label = key or "Sans statut"

                group_key = key or "__empty_status__"
                group_label = label

                if group_key not in grouped:
                    grouped[group_key] = {
                        "group_key": group_key,
                        "group_label": group_label,
                        "total_items": 0,
                        "items": [],
                    }

                grouped[group_key]["items"].append(item)
                grouped[group_key]["total_items"] += 1

            elif group_by == "tag":
                tags = list(item.get("tags") or [])
                if not tags:
                    tags = ["Sans tag"]

                for tag in tags:
                    group_key = str(tag or "Sans tag")
                    group_label = group_key

                    if group_key not in grouped:
                        grouped[group_key] = {
                            "group_key": group_key,
                            "group_label": group_label,
                            "total_items": 0,
                            "items": [],
                        }

                    grouped[group_key]["items"].append(item)
                    grouped[group_key]["total_items"] += 1

            else:
                tt = item.get("target_type")
                tid = item.get("target_id")

                if tt is None and tid is None:
                    group_key = "__no_target__"
                    group_label = "Sans cible"
                else:
                    group_key = f"{tt}:{tid}"
                    group_label = f"{tt}:{tid}"

                if group_key not in grouped:
                    grouped[group_key] = {
                        "group_key": group_key,
                        "group_label": group_label,
                        "total_items": 0,
                        "items": [],
                    }

                grouped[group_key]["items"].append(item)
                grouped[group_key]["total_items"] += 1

        groups = list(grouped.values())
        groups.sort(key=lambda g: (-int(g["total_items"]), str(g["group_label"]).lower()))
        return groups
    
    
    @staticmethod
    def library_favorites_grouped(
        cur,
        *,
        user_id: int,
        q: str = "",
        tags: Optional[List[str]] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        sort: str = "created_at",
        order: str = "desc",
        group_by: str = "target",
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        # On prend une fenêtre plus large que limit pour grouper correctement en V1
        fetch_limit = max(limit * 5, 100)

        _total, items = RevisionFavRepo.library_favorites_list(
            cur,
            user_id=user_id,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            limit=fetch_limit,
            offset=0,
        )

        groups = RevisionColRepo._group_items(items, group_by=group_by)
        total_groups = len(groups)
        paged_groups = groups[offset: offset + limit]
        return total_groups, paged_groups

    @staticmethod
    def library_published_grouped(
        cur,
        *,
        user_id: int,
        q: str = "",
        tags: Optional[List[str]] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        sort: str = "published_at",
        order: str = "desc",
        group_by: str = "target",
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        fetch_limit = max(limit * 5, 100)

        _total, items = RevisionFavRepo.library_published_list(
            cur,
            user_id=user_id,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            limit=fetch_limit,
            offset=0,
        )

        groups = RevisionColRepo._group_items(items, group_by=group_by)
        total_groups = len(groups)
        paged_groups = groups[offset: offset + limit]
        return total_groups, paged_groups

    @staticmethod
    def library_recent_grouped(
        cur,
        *,
        user_id: int,
        q: str = "",
        tags: Optional[List[str]] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        sort: str = "viewed_at",
        order: str = "desc",
        group_by: str = "target",
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        fetch_limit = max(limit * 5, 100)

        _total, items = RevisionFavRepo.library_recent_list(
            cur,
            user_id=user_id,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            limit=fetch_limit,
            offset=0,
        )

        groups = RevisionColRepo._group_items(items, group_by=group_by)
        total_groups = len(groups)
        paged_groups = groups[offset: offset + limit]
        return total_groups, paged_groups
    
    @staticmethod
    def get_collection_overview(
        cur,
        *,
        user_id: int,
        collection_id: int,
    ) -> Dict[str, Any]:
        cur.execute(
            """
            SELECT 1
            FROM revision.collections
            WHERE user_id = %s
            AND id = %s
            """,
            (user_id, collection_id),
        )
        if cur.fetchone() is None:
            raise ValueError("collection not found")

        cur.execute(
            """
            SELECT COUNT(*)::int AS total_items
            FROM revision.collection_items
            WHERE collection_id = %s
            """,
            (collection_id,),
        )
        total_items = int(cur.fetchone()[0] or 0)

        cur.execute(
            """
            SELECT COUNT(*)::int AS total_favorites
            FROM revision.collection_items ci
            JOIN revision.user_favorites f
            ON f.sheet_id = ci.sheet_id
            AND f.user_id = %s
            WHERE ci.collection_id = %s
            """,
            (user_id, collection_id),
        )
        total_favorites = int(cur.fetchone()[0] or 0)

        cur.execute(
            """
            SELECT COUNT(DISTINCT t.tag)::int AS total_distinct_tags
            FROM revision.collection_items ci
            JOIN revision.revision_sheets s ON s.id = ci.sheet_id
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE ci.collection_id = %s
            AND t.tag IS NOT NULL
            AND t.tag <> ''
            """,
            (collection_id,),
        )
        total_distinct_tags = int(cur.fetchone()[0] or 0)

        cur.execute(
            """
            SELECT COUNT(DISTINCT (COALESCE(s.target_type, '') || ':' || COALESCE(s.target_id::text, '')))::int
            FROM revision.collection_items ci
            JOIN revision.revision_sheets s ON s.id = ci.sheet_id
            WHERE ci.collection_id = %s
            """,
            (collection_id,),
        )
        total_targets = int(cur.fetchone()[0] or 0)

        cur.execute(
            """
            SELECT
                t.tag AS tag,
                COUNT(*)::int AS count
            FROM revision.collection_items ci
            JOIN revision.revision_sheets s ON s.id = ci.sheet_id
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE ci.collection_id = %s
            AND t.tag IS NOT NULL
            AND t.tag <> ''
            GROUP BY t.tag
            ORDER BY COUNT(*) DESC, t.tag ASC
            LIMIT 8
            """,
            (collection_id,),
        )
        top_tags = _fetchall_dict(cur)

        cur.execute(
            """
            SELECT
                COALESCE(s.status, 'unknown') AS status,
                COUNT(*)::int AS count
            FROM revision.collection_items ci
            JOIN revision.revision_sheets s ON s.id = ci.sheet_id
            WHERE ci.collection_id = %s
            GROUP BY COALESCE(s.status, 'unknown')
            ORDER BY COUNT(*) DESC, status ASC
            """,
            (collection_id,),
        )
        by_status = _fetchall_dict(cur)

        return {
            "collection_id": collection_id,
            "total_items": total_items,
            "total_favorites": total_favorites,
            "total_distinct_tags": total_distinct_tags,
            "total_targets": total_targets,
            "top_tags": top_tags,
            "by_status": by_status,
        }
    
    @staticmethod
    def duplicate_collection(
        cur,
        *,
        user_id: int,
        collection_id: int,
    ) -> Dict[str, Any]:
        cur.execute(
            """
            SELECT
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes
            FROM revision.collections
            WHERE user_id = %s
            AND id = %s
            """,
            (user_id, collection_id),
        )
        src = _fetchone_dict(cur)
        if src is None:
            raise ValueError("collection not found")

        cur.execute(
            """
            INSERT INTO revision.collections (
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s, 0, NULL, NOW(), NOW())
            RETURNING
                id,
                user_id,
                name,
                description,
                collection_type,
                goal,
                session_label,
                exam_date,
                is_archived,
                priority,
                estimated_duration_minutes,
                progress_percent,
                last_studied_at,
                created_at,
                updated_at
            """,
            (
                user_id,
                f"{src['name']} (copie)",
                src.get("description"),
                src["collection_type"],
                src.get("goal"),
                src.get("session_label"),
                src.get("exam_date"),
                int(src.get("priority") or 3),
                src.get("estimated_duration_minutes"),
            ),
        )
        new_collection = _fetchone_dict(cur)
        new_collection_id = int(new_collection["id"])

        cur.execute(
            """
            INSERT INTO revision.collection_items (collection_id, sheet_id, position, created_at)
            SELECT %s, sheet_id, position, NOW()
            FROM revision.collection_items
            WHERE collection_id = %s
            ON CONFLICT (collection_id, sheet_id) DO NOTHING
            """,
            (new_collection_id, collection_id),
        )

        return new_collection