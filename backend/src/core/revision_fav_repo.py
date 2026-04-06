from __future__ import annotations
from psycopg2.extras import Json
from typing import Any, Dict, List, Optional, Tuple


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


class RevisionFavRepo:
    @staticmethod
    def favorite_add(cur, user_id: int, sheet_id: int) -> None:
        cur.execute(
            """
            INSERT INTO revision.user_favorites (user_id, sheet_id)
            VALUES (%s, %s)
            ON CONFLICT (user_id, sheet_id) DO NOTHING
            """,
            (user_id, sheet_id),
        )

    @staticmethod
    def favorite_remove(cur, user_id: int, sheet_id: int) -> int:
        cur.execute(
            """
            DELETE FROM revision.user_favorites
            WHERE user_id = %s AND sheet_id = %s
            """,
            (user_id, sheet_id),
        )
        return cur.rowcount or 0

    @staticmethod
    def favorites_list(
        cur,
        *,
        user_id: int,
        limit: int,
        offset: int,
        sort: str = "created_at",
        order: str = "desc",
    ) -> Tuple[int, List[Dict[str, Any]]]:
        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        sort = (sort or "created_at").strip().lower()
        order = (order or "desc").strip().lower()
        if order not in ("asc", "desc"):
            order = "desc"

        if sort == "updated_at":
            order_by = f"s.updated_at {order} NULLS LAST, f.created_at DESC"
        elif sort == "title":
            order_by = f"s.title {order}, f.created_at DESC"
        else:
            order_by = "f.created_at DESC"

        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.user_favorites f
            WHERE f.user_id = %s
            """,
            (user_id,),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            f"""
            SELECT
                s.id AS sheet_id,
                s.title,
                s.updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                f.created_at AS favorited_at
            FROM revision.user_favorites f
            JOIN revision.revision_sheets s ON s.id = f.sheet_id
            WHERE f.user_id = %s
            ORDER BY {order_by}
            LIMIT %s OFFSET %s
            """,
            (user_id, limit, offset),
        )
        rows = _fetchall_dict(cur)
        for r in rows:
            r["tags"] = list(r.get("tags") or [])
        return total, rows

    @staticmethod
    def _normalize_tags(tags: Optional[List[str]]) -> List[str]:
        out: List[str] = []
        seen = set()
        for t in tags or []:
            if t is None:
                continue
            s = str(t).strip().lower()
            if not s or s in seen:
                continue
            seen.add(s)
            out.append(s)
        return out

    @staticmethod
    def library_favorites_list(
        cur,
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
    ) -> Tuple[int, List[Dict[str, Any]]]:
        q = (q or "").strip()
        tags_norm = RevisionFavRepo._normalize_tags(tags)

        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        sort = (sort or "created_at").strip().lower()
        order = (order or "desc").strip().lower()
        if order not in ("asc", "desc"):
            order = "desc"

        if sort == "updated_at":
            order_by_sql = f"s.updated_at {order} NULLS LAST, f.created_at DESC, s.id DESC"
        elif sort == "title":
            order_by_sql = f"s.title {order}, f.created_at DESC, s.id DESC"
        else:
            order_by_sql = "f.created_at DESC, s.id DESC"

        where_sql_parts = ["f.user_id = %s"]
        params: List[Any] = [user_id]

        if q:
            where_sql_parts.append(
                "(s.title ILIKE %s OR COALESCE(s.content_md, '') ILIKE %s)"
            )
            like = f"%{q}%"
            params.extend([like, like])

        if target_type is not None:
            where_sql_parts.append("s.target_type = %s")
            params.append(target_type)

        if target_id is not None:
            where_sql_parts.append("s.target_id = %s")
            params.append(int(target_id))

        if tags_norm:
            where_sql_parts.append("COALESCE(s.tags, ARRAY[]::text[]) @> %s")
            params.append(tags_norm)

        where_sql = " AND ".join(where_sql_parts)

        cur.execute(
            f"""
            SELECT COUNT(*)::int
            FROM revision.user_favorites f
            JOIN revision.revision_sheets s ON s.id = f.sheet_id
            WHERE {where_sql}
            """,
            tuple(params),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            f"""
            SELECT
                s.id AS sheet_id,
                s.title,
                s.status,
                s.target_type,
                s.target_id,
                s.updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                TRUE AS is_favorite,
                f.created_at AS favorited_at,
                NULL::timestamptz AS published_at
            FROM revision.user_favorites f
            JOIN revision.revision_sheets s ON s.id = f.sheet_id
            WHERE {where_sql}
            ORDER BY {order_by_sql}
            LIMIT %s OFFSET %s
            """,
            tuple(params + [limit, offset]),
        )

        rows = _fetchall_dict(cur)
        for r in rows:
            r["tags"] = list(r.get("tags") or [])
            r["is_favorite"] = True
        return total, rows

    @staticmethod
    def library_published_list(
        cur,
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
    ) -> Tuple[int, List[Dict[str, Any]]]:
        q = (q or "").strip()
        tags_norm = RevisionFavRepo._normalize_tags(tags)

        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        sort = (sort or "published_at").strip().lower()
        order = (order or "desc").strip().lower()
        if order not in ("asc", "desc"):
            order = "desc"

        if sort == "updated_at":
            order_by_sql = f"s.updated_at {order} NULLS LAST, p.published_at DESC, s.id DESC"
        elif sort == "title":
            order_by_sql = f"s.title {order}, p.published_at DESC, s.id DESC"
        else:
            order_by_sql = "p.published_at DESC, s.id DESC"

        where_sql_parts = []
        params: List[Any] = [user_id]

        if q:
            where_sql_parts.append(
                "(s.title ILIKE %s OR COALESCE(s.content_md, '') ILIKE %s)"
            )
            like = f"%{q}%"
            params.extend([like, like])

        if target_type is not None:
            where_sql_parts.append("s.target_type = %s")
            params.append(target_type)

        if target_id is not None:
            where_sql_parts.append("s.target_id = %s")
            params.append(int(target_id))

        if tags_norm:
            where_sql_parts.append("COALESCE(s.tags, ARRAY[]::text[]) @> %s")
            params.append(tags_norm)

        where_sql = ""
        if where_sql_parts:
            where_sql = " AND " + " AND ".join(where_sql_parts)

        base_cte = """
            WITH published AS (
                SELECT
                    (e.event_props->>'sheet_id')::int AS sheet_id,
                    MAX(e.created_at) AS published_at
                FROM analytics.events e
                WHERE e.user_id = %s
                  AND e.event_name = 'sheet_published'
                  AND e.event_props ? 'sheet_id'
                GROUP BY (e.event_props->>'sheet_id')::int
            )
        """

        cur.execute(
            base_cte
            + f"""
            SELECT COUNT(*)::int
            FROM published p
            JOIN revision.revision_sheets s ON s.id = p.sheet_id
            WHERE 1=1
            {where_sql}
            """,
            tuple(params),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            base_cte
            + f"""
            SELECT
                s.id AS sheet_id,
                s.title,
                s.status,
                s.target_type,
                s.target_id,
                s.updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                COALESCE(f.sheet_id IS NOT NULL, FALSE) AS is_favorite,
                f.created_at AS favorited_at,
                p.published_at
            FROM published p
            JOIN revision.revision_sheets s ON s.id = p.sheet_id
            LEFT JOIN revision.user_favorites f
              ON f.sheet_id = s.id AND f.user_id = %s
            WHERE 1=1
            {where_sql}
            ORDER BY {order_by_sql}
            LIMIT %s OFFSET %s
            """,
            tuple([user_id, user_id] + params[1:] + [limit, offset]),
        )

        rows = _fetchall_dict(cur)
        for r in rows:
            r["tags"] = list(r.get("tags") or [])
            r["is_favorite"] = bool(r.get("is_favorite") or False)
        return total, rows

    @staticmethod
    def _library_top_tags_from_favorites(
        cur,
        *,
        user_id: int,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                t.tag AS tag,
                COUNT(*)::int AS count
            FROM revision.user_favorites f
            JOIN revision.revision_sheets s ON s.id = f.sheet_id
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE f.user_id = %s
              AND t.tag IS NOT NULL
              AND t.tag <> ''
            GROUP BY t.tag
            ORDER BY COUNT(*) DESC, t.tag ASC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def _library_top_tags_from_published(
        cur,
        *,
        user_id: int,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            WITH published AS (
                SELECT
                    (e.event_props->>'sheet_id')::int AS sheet_id,
                    MAX(e.created_at) AS published_at
                FROM analytics.events e
                WHERE e.user_id = %s
                  AND e.event_name = 'sheet_published'
                  AND e.event_props ? 'sheet_id'
                GROUP BY (e.event_props->>'sheet_id')::int
            )
            SELECT
                t.tag AS tag,
                COUNT(*)::int AS count
            FROM published p
            JOIN revision.revision_sheets s ON s.id = p.sheet_id
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
              AND t.tag <> ''
            GROUP BY t.tag
            ORDER BY COUNT(*) DESC, t.tag ASC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def library_overview(
        cur,
        *,
        user_id: int,
        latest_limit: int = 5,
        tags_limit: int = 8,
    ) -> Dict[str, Any]:
        latest_limit = max(1, min(int(latest_limit), 20))
        tags_limit = max(1, min(int(tags_limit), 20))

        favorites_count, latest_favorites = RevisionFavRepo.library_favorites_list(
            cur,
            user_id=user_id,
            q="",
            tags=None,
            target_type=None,
            target_id=None,
            sort="created_at",
            order="desc",
            limit=latest_limit,
            offset=0,
        )

        published_count, latest_published = RevisionFavRepo.library_published_list(
            cur,
            user_id=user_id,
            q="",
            tags=None,
            target_type=None,
            target_id=None,
            sort="published_at",
            order="desc",
            limit=latest_limit,
            offset=0,
        )

        recent_count, _latest_recent = RevisionFavRepo.library_recent_list(
            cur,
            user_id=user_id,
            q="",
            tags=None,
            target_type=None,
            target_id=None,
            sort="viewed_at",
            order="desc",
            limit=latest_limit,
            offset=0,
        )

        favorite_tags = RevisionFavRepo._library_top_tags_from_favorites(
            cur,
            user_id=user_id,
            limit=tags_limit,
        )
        published_tags = RevisionFavRepo._library_top_tags_from_published(
            cur,
            user_id=user_id,
            limit=tags_limit,
        )

        return {
            "favorites_count": favorites_count,
            "published_count": published_count,
            "recent_count": recent_count,
            "favorite_tags": favorite_tags,
            "published_tags": published_tags,
            "latest_favorites": latest_favorites,
            "latest_published": latest_published,
        }

    @staticmethod
    def sheet_exists(cur, *, sheet_id: int) -> bool:
        cur.execute(
            """
            SELECT 1
            FROM revision.revision_sheets
            WHERE id = %s
            """,
            (sheet_id,),
        )
        return cur.fetchone() is not None


    @staticmethod
    def sheet_view_upsert(cur, *, user_id: int, sheet_id: int) -> Dict[str, Any]:
        cur.execute(
            """
            INSERT INTO revision.sheet_views (user_id, sheet_id, viewed_at)
            VALUES (%s, %s, NOW())
            ON CONFLICT (user_id, sheet_id)
            DO UPDATE SET viewed_at = EXCLUDED.viewed_at
            RETURNING sheet_id, viewed_at
            """,
            (user_id, sheet_id),
        )
        return _fetchone_dict(cur)
        
    @staticmethod
    def library_recent_list(
        cur,
        *,
        user_id: int,
        q: str = "",
        tags: Optional[List[str]] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        sort: str = "viewed_at",
        order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        q = (q or "").strip()
        tags_norm = RevisionFavRepo._normalize_tags(tags)

        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        sort = (sort or "viewed_at").strip().lower()
        order = (order or "desc").strip().lower()
        if order not in ("asc", "desc"):
            order = "desc"

        if sort == "updated_at":
            order_by_sql = f"s.updated_at {order} NULLS LAST, v.viewed_at DESC, s.id DESC"
        elif sort == "title":
            order_by_sql = f"s.title {order}, v.viewed_at DESC, s.id DESC"
        else:
            sort = "viewed_at"
            order_by_sql = f"v.viewed_at {order}, s.id DESC"

        where_sql_parts = ["v.user_id = %s"]
        params: List[Any] = [user_id]

        if q:
            where_sql_parts.append(
                "(s.title ILIKE %s OR COALESCE(s.content_md, '') ILIKE %s)"
            )
            like = f"%{q}%"
            params.extend([like, like])

        if target_type is not None:
            where_sql_parts.append("s.target_type = %s")
            params.append(target_type)

        if target_id is not None:
            where_sql_parts.append("s.target_id = %s")
            params.append(int(target_id))

        if tags_norm:
            where_sql_parts.append("COALESCE(s.tags, ARRAY[]::text[]) @> %s")
            params.append(tags_norm)

        where_sql = " AND ".join(where_sql_parts)

        # total
        cur.execute(
            f"""
            SELECT COUNT(*)::int
            FROM revision.sheet_views v
            JOIN revision.revision_sheets s ON s.id = v.sheet_id
            WHERE {where_sql}
            """,
            tuple(params),
        )
        total = int(cur.fetchone()[0] or 0)

        # liste
        cur.execute(
            f"""
            SELECT
                s.id AS sheet_id,
                s.title,
                s.status,
                s.target_type,
                s.target_id,
                s.updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                COALESCE(f.sheet_id IS NOT NULL, FALSE) AS is_favorite,
                f.created_at AS favorited_at,
                NULL::timestamptz AS published_at,
                v.viewed_at
            FROM revision.sheet_views v
            JOIN revision.revision_sheets s ON s.id = v.sheet_id
            LEFT JOIN revision.user_favorites f
            ON f.sheet_id = s.id AND f.user_id = %s
            WHERE {where_sql}
            ORDER BY {order_by_sql}
            LIMIT %s OFFSET %s
            """,
            tuple([user_id] + params + [limit, offset]),
        )

        rows = _fetchall_dict(cur)
        for r in rows:
            r["tags"] = list(r.get("tags") or [])
            r["is_favorite"] = bool(r.get("is_favorite") or False)
        return total, rows
        

    @staticmethod
    def get_library_preferences(cur, *, user_id: int) -> Dict[str, Any]:
        cur.execute(
            """
            SELECT
                user_id,
                default_sort,
                default_order,
                default_view_mode,
                last_filters,
                updated_at
            FROM revision.user_library_preferences
            WHERE user_id = %s
            """,
            (user_id,),
        )
        row = _fetchone_dict(cur)

        if row is not None:
            row["last_filters"] = row.get("last_filters") or {}
            return row

        return {
            "user_id": int(user_id),
            "default_sort": "updated_at",
            "default_order": "desc",
            "default_view_mode": "list",
            "last_filters": {},
            "updated_at": None,
        }
    
    @staticmethod
    def upsert_library_preferences(
        cur,
        *,
        user_id: int,
        default_sort: str,
        default_order: str,
        default_view_mode: str,
        last_filters: Dict[str, Any],
    ) -> Dict[str, Any]:
        cur.execute(
            """
            INSERT INTO revision.user_library_preferences (
                user_id,
                default_sort,
                default_order,
                default_view_mode,
                last_filters,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, NOW())
            ON CONFLICT (user_id)
            DO UPDATE SET
                default_sort = EXCLUDED.default_sort,
                default_order = EXCLUDED.default_order,
                default_view_mode = EXCLUDED.default_view_mode,
                last_filters = EXCLUDED.last_filters,
                updated_at = NOW()
            RETURNING
                user_id,
                default_sort,
                default_order,
                default_view_mode,
                last_filters,
                updated_at
            """,
            (
                user_id,
                default_sort,
                default_order,
                default_view_mode,
                Json(last_filters or {}),
            ),
        )
        row = _fetchone_dict(cur)
        row["last_filters"] = row.get("last_filters") or {}
        return row
    
    @staticmethod
    def create_saved_library_view(cur, *, user_id: int, name: str, scope: str,
                                  filters_json: Dict[str, Any], sort: str, order_dir: str,
                                  view_mode: str) -> Dict[str, Any]:
        cur.execute("""
        INSERT INTO revision.saved_library_views(
                    user_id, name, scope, filters_json,
                    sort, order_dir, view_mode, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                    RETURNING *
        """, (
                user_id,
                name,
                scope,
                Json(filters_json or {}),
                sort,
                order_dir,
                view_mode,
            ),)
        row = _fetchone_dict(cur)
        row["filters_json"] = row.get("filters_json") or {}
        return row
    
    @staticmethod
    def list_saved_library_views(cur, *, user_id: int) -> Tuple[int, List[Dict[str, Any]]]:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.saved_library_views
            WHERE user_id = %s
            """,
            (user_id,),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            """
            SELECT *
            FROM revision.saved_library_views
            WHERE user_id = %s
            ORDER BY updated_at DESC, id DESC
            """,
            (user_id,),
        )
        rows = _fetchall_dict(cur)
        for row in rows:
            row["filters_json"] = row.get("filters_json") or {}
        return total, rows
        
    @staticmethod
    def get_saved_library_view(
        cur, *,  user_id: int, view_id: int
    ) -> Optional[Dict[str, Any]]:
        cur.execute("""
        SELECT * FROM revision.saved_library_views
                    WHERE user_id = %s
                    AND id = %s
        """,(user_id, view_id),)
        row = _fetchone_dict(cur)
        if row is not None:
            row["filters_json"] = row.get("filters_json") or {}
        return row
    
    @staticmethod
    def update_saved_library_view(
        cur,
        *,
        user_id: int,
        view_id: int,
        name: str,
        scope: str,
        filters_json: Dict[str, Any],
        sort: str,
        order_dir: str,
        view_mode: str,
    ) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            UPDATE revision.saved_library_views
            SET
                name = %s,
                scope = %s,
                filters_json = %s,
                sort = %s,
                order_dir = %s,
                view_mode = %s,
                updated_at = NOW()
            WHERE user_id = %s
              AND id = %s
            RETURNING
                id,
                user_id,
                name,
                scope,
                filters_json,
                sort,
                order_dir,
                view_mode,
                created_at,
                updated_at
            """,
            (
                name,
                scope,
                Json(filters_json or {}),
                sort,
                order_dir,
                view_mode,
                user_id,
                view_id,
            ),
        )
        row = _fetchone_dict(cur)
        if row is not None:
            row["filters_json"] = row.get("filters_json") or {}
        return row

    @staticmethod
    def delete_saved_library_view(
        cur,
        *,
        user_id: int,
        view_id: int,
    ) -> int:
        cur.execute(
            """
            DELETE FROM revision.saved_library_views
            WHERE user_id = %s
              AND id = %s
            """,
            (user_id, view_id),
        )
        return cur.rowcount or 0
    
    @staticmethod
    def get_sheet_context(
        cur, *, sheet_id: int
    ) -> Optional[Dict[str, Any]]:
        cur.execute("""
        SELECT s.id AS sheet_id, s.title, s.status, s.target_type,
                    s.target_id, COALESCE(s.tags, ARRAY[]::text[]) AS tags
                    FROM revision.revision_sheets s
                    WHERE s.id = %s
        """,(sheet_id,),)
        row = _fetchone_dict(cur)
        if row is not None:
            row["tags"] = list(row.get("tags") or [])
            return row
    
    @staticmethod
    def related_recently_viewed_list(
        cur,
        *,
        user_id: int,
        sheet_id: int,
        limit: int = 10,
        offset: int = 0,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        limit = max(1, min(int(limit), 50))
        offset = max(0, int(offset))

        source = RevisionFavRepo.get_sheet_context(cur, sheet_id=sheet_id)
        if source is None:
            return 0, []

        cur.execute(
            """
            WITH source_sheet AS (
                SELECT
                    s.id,
                    s.target_type,
                    s.target_id,
                    COALESCE(s.tags, ARRAY[]::text[]) AS tags
                FROM revision.revision_sheets s
                WHERE s.id = %s
            ),
            candidates AS (
                SELECT
                    s.id AS sheet_id,
                    s.title,
                    s.status,
                    s.target_type,
                    s.target_id,
                    s.updated_at,
                    COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                    COALESCE(f.sheet_id IS NOT NULL, FALSE) AS is_favorite,
                    f.created_at AS favorited_at,
                    v.viewed_at,
                    (
                        CASE
                            WHEN s.target_id IS NOT NULL
                             AND src.target_id IS NOT NULL
                             AND s.target_id = src.target_id
                            THEN 3 ELSE 0
                        END
                        +
                        CASE
                            WHEN s.target_type IS NOT NULL
                             AND src.target_type IS NOT NULL
                             AND s.target_type = src.target_type
                            THEN 2 ELSE 0
                        END
                        +
                        COALESCE((
                            SELECT COUNT(*)::int
                            FROM unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
                            WHERE t.tag = ANY(src.tags)
                        ), 0)
                    )::int AS relevance_score
                FROM revision.revision_sheets s
                CROSS JOIN source_sheet src
                LEFT JOIN revision.user_favorites f
                    ON f.sheet_id = s.id
                   AND f.user_id = %s
                LEFT JOIN revision.sheet_views v
                    ON v.sheet_id = s.id
                   AND v.user_id = %s
                WHERE s.id <> src.id
                  AND (
                        (s.target_type IS NOT NULL AND src.target_type IS NOT NULL AND s.target_type = src.target_type)
                     OR (s.target_id IS NOT NULL AND src.target_id IS NOT NULL AND s.target_id = src.target_id)
                     OR COALESCE(s.tags, ARRAY[]::text[]) && src.tags
                  )
            )
            SELECT COUNT(*)::int
            FROM candidates
            WHERE relevance_score > 0
            """,
            (sheet_id, user_id, user_id),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            """
            WITH source_sheet AS (
                SELECT
                    s.id,
                    s.target_type,
                    s.target_id,
                    COALESCE(s.tags, ARRAY[]::text[]) AS tags
                FROM revision.revision_sheets s
                WHERE s.id = %s
            ),
            candidates AS (
                SELECT
                    s.id AS sheet_id,
                    s.title,
                    s.status,
                    s.target_type,
                    s.target_id,
                    s.updated_at,
                    COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                    COALESCE(f.sheet_id IS NOT NULL, FALSE) AS is_favorite,
                    f.created_at AS favorited_at,
                    v.viewed_at,
                    (
                        CASE
                            WHEN s.target_id IS NOT NULL
                             AND src.target_id IS NOT NULL
                             AND s.target_id = src.target_id
                            THEN 3 ELSE 0
                        END
                        +
                        CASE
                            WHEN s.target_type IS NOT NULL
                             AND src.target_type IS NOT NULL
                             AND s.target_type = src.target_type
                            THEN 2 ELSE 0
                        END
                        +
                        COALESCE((
                            SELECT COUNT(*)::int
                            FROM unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
                            WHERE t.tag = ANY(src.tags)
                        ), 0)
                    )::int AS relevance_score
                FROM revision.revision_sheets s
                CROSS JOIN source_sheet src
                LEFT JOIN revision.user_favorites f
                    ON f.sheet_id = s.id
                   AND f.user_id = %s
                LEFT JOIN revision.sheet_views v
                    ON v.sheet_id = s.id
                   AND v.user_id = %s
                WHERE s.id <> src.id
                  AND (
                        (s.target_type IS NOT NULL AND src.target_type IS NOT NULL AND s.target_type = src.target_type)
                     OR (s.target_id IS NOT NULL AND src.target_id IS NOT NULL AND s.target_id = src.target_id)
                     OR COALESCE(s.tags, ARRAY[]::text[]) && src.tags
                  )
            )
            SELECT
                sheet_id,
                title,
                status,
                target_type,
                target_id,
                updated_at,
                tags,
                is_favorite,
                favorited_at,
                viewed_at,
                relevance_score
            FROM candidates
            WHERE relevance_score > 0
            ORDER BY
                relevance_score DESC,
                viewed_at DESC NULLS LAST,
                is_favorite DESC,
                updated_at DESC NULLS LAST,
                sheet_id DESC
            LIMIT %s OFFSET %s
            """,
            (sheet_id, user_id, user_id, limit, offset),
        )

        rows = _fetchall_dict(cur)
        for row in rows:
            row["tags"] = list(row.get("tags") or [])
            row["is_favorite"] = bool(row.get("is_favorite") or False)

        return total, rows
    