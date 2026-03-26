from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from psycopg2.extras import Json
import unicodedata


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


def _row_id(row) -> int:
    if row is None:
        raise ValueError("RETURNING a renvoyé None")
    return int(row["id"]) if isinstance(row, dict) else int(row[0])

class TagsRepo:

    @staticmethod
    def normalize_tag_value(tag: str) -> str:
        tag = unicodedata.normalize("NFD", tag).encode("ascii", "ignore").decode("utf-8")
        return tag.strip().lower()

    @staticmethod
    def _normalize_tag_value(tag: Any) -> str:
        if tag is None:
            return ""
        return str(tag).strip().lower()
    
    @staticmethod
    def update_sheet_tags(cur, sheet_id: int, tags: List[str]) -> Dict[str, Any]:
        norm = []
        seen = set()

        for t in (tags or []):
            s = TagsRepo.normalize_tag_value(t)
            if not s:
                continue
            if s in seen:
                continue
            seen.add(s)
            norm.append(s)

        cur.execute(
            """
            UPDATE revision.revision_sheets
            SET tags = %s, updated_at = NOW()
            WHERE id = %s
            RETURNING id, tags
            """,
            (norm, sheet_id),
        )
        row = _fetchone_dict(cur)
        if row is None:
            raise ValueError("sheet not found")
        return row
    
    @staticmethod
    def suggest_tags(
        cur,
        *,
        user_id: int,
        q: str,
        limit: int = 10,
        favorite_only: bool = False,
    ):
        q = TagsRepo.normalize_tag_value(q)  
        limit = max(1, min(int(limit), 50))

        fav_sql = ""
        params = [q, limit]

        if favorite_only:
            fav_sql = """
                AND EXISTS (
                    SELECT 1
                    FROM revision.user_favorites f
                    WHERE f.sheet_id = s.id
                    AND f.user_id = %s
                )
            """
            params = [q, user_id, limit]

        cur.execute(
            f"""
            SELECT
            t.tag AS tag,
            COUNT(*)::int AS count
            FROM revision.revision_sheets s
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
            AND lower(trim(t.tag)) LIKE ('%%' || %s || '%%')
            {fav_sql}
            GROUP BY t.tag
            ORDER BY COUNT(*) DESC, t.tag ASC
            LIMIT %s
            """,
            tuple(params),
        )
        return _fetchall_dict(cur)
    
    @staticmethod
    def list_tags(
        cur,
        *,
        user_id: int,
        q: str = "",
        limit: int = 20,
        offset: int = 0,
        favorite_only: bool = False,
    ) -> Tuple[int, List[Dict[str, Any]]]:
        q = TagsRepo._normalize_tag_value(q)
        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        fav_sql = ""
        params_count: List[Any] = []
        params_items: List[Any] = []

        if favorite_only:
            fav_sql = """
                AND EXISTS (
                    SELECT 1
                    FROM revision.user_favorites f
                    WHERE f.sheet_id = s.id
                      AND f.user_id = %s
                )
            """
            params_count.append(user_id)
            params_items.append(user_id)

        if q:
            q_sql = "AND lower(trim(t.tag)) LIKE ('%%' || %s || '%%')"
            params_count.append(q)
            params_items.append(q)
        else:
            q_sql = ""

        cur.execute(
            f"""
            WITH tag_rows AS (
                SELECT DISTINCT lower(trim(t.tag)) AS tag
                FROM revision.revision_sheets s
                CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
                WHERE t.tag IS NOT NULL
                  AND trim(t.tag) <> ''
                  {fav_sql}
                  {q_sql}
            )
            SELECT COUNT(*)::int AS total
            FROM tag_rows
            """,
            tuple(params_count),
        )
        total = int(cur.fetchone()[0] or 0)

        cur.execute(
            f"""
            SELECT
                lower(trim(t.tag)) AS tag,
                COUNT(*)::int AS count
            FROM revision.revision_sheets s
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
              AND trim(t.tag) <> ''
              {fav_sql}
              {q_sql}
            GROUP BY lower(trim(t.tag))
            ORDER BY COUNT(*) DESC, lower(trim(t.tag)) ASC
            LIMIT %s OFFSET %s
            """,
            tuple(params_items + [limit, offset]),
        )
        rows = _fetchall_dict(cur)
        return total, rows
    
    @staticmethod
    def get_tags_stats(
        cur,
        *,
        user_id: int,
        favorite_only: bool = False,
        top_limit: int = 10,
    ) -> Dict[str, Any]:
        top_limit = max(1, min(int(top_limit), 50))

        fav_sql = ""
        base_params: List[Any] = []

        if favorite_only:
            fav_sql = """
                AND EXISTS (
                    SELECT 1
                    FROM revision.user_favorites f
                    WHERE f.sheet_id = s.id
                      AND f.user_id = %s
                )
            """
            base_params.append(user_id)

        cur.execute(
            f"""
            SELECT COUNT(DISTINCT lower(trim(t.tag)))::int AS total_distinct_tags
            FROM revision.revision_sheets s
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
              AND trim(t.tag) <> ''
              {fav_sql}
            """,
            tuple(base_params),
        )
        total_distinct_tags = int(cur.fetchone()[0] or 0)

        cur.execute(
            f"""
            SELECT COUNT(*)::int AS total_tag_assignments
            FROM revision.revision_sheets s
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
              AND trim(t.tag) <> ''
              {fav_sql}
            """,
            tuple(base_params),
        )
        total_tag_assignments = int(cur.fetchone()[0] or 0)

        cur.execute(
            f"""
            SELECT
                lower(trim(t.tag)) AS tag,
                COUNT(*)::int AS count
            FROM revision.revision_sheets s
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
              AND trim(t.tag) <> ''
              {fav_sql}
            GROUP BY lower(trim(t.tag))
            ORDER BY COUNT(*) DESC, lower(trim(t.tag)) ASC
            LIMIT %s
            """,
            tuple(base_params + [top_limit]),
        )
        top_tags = _fetchall_dict(cur)

        return {
            "total_distinct_tags": total_distinct_tags,
            "total_tag_assignments": total_tag_assignments,
            "top_tags": top_tags,
        }
    
    @staticmethod
    def rename_tag(cur, *, old_tag: str, new_tag: str) -> Dict[str, Any]:
        cur.execute("""
            UPDATE revision.revision_sheets
                    SET tags = ARRAY(
                    SELECT CASE WHEN tag = %s THEN %s ELSE tag END
                    FROM unnest(tags) AS tag
                    )
                    WHERE %s = ANY(tags)
                    RETURNING id, tags
        """,(old_tag, new_tag, old_tag),)
        row = _fetchone_dict(cur)
        if row is None:
            raise ValueError(f"Tag{old_tag} not found")
        return row
    
    @staticmethod
    def merge_tags(cur, *, source_tag: str, target_tag: str) -> Dict[str, Any]:
        cur.execute(
            """
            WITH updated AS (
                UPDATE revision.revision_sheets
                SET tags = ARRAY(
                    SELECT CASE WHEN tag = %s THEN %s ELSE tag END
                    FROM unnest(tags) AS tag
                )
                WHERE %s = ANY(tags)
                RETURNING id
            )
            SELECT COUNT(*) AS affected_sheets FROM updated
            """,
            (source_tag, target_tag, source_tag),
        )
        row = _fetchone_dict(cur)
        if row is None:
            raise ValueError(f"Tag {source_tag} not found.")
        return {"affected_sheets": row["affected_sheets"]}
    
    @staticmethod
    def remove_tag(cur, *, tag: str) -> Dict[str, Any]:
        cur.execute(
            """
            WITH updated AS (
                UPDATE revision.revision_sheets
                SET tags = ARRAY(
                    SELECT tag
                    FROM unnest(tags) AS tag
                    WHERE tag <> %s
                )
                WHERE %s = ANY(tags)
                RETURNING id
            )
            SELECT COUNT(*) AS affected_sheets FROM updated
            """,
            (tag, tag),
        )
        row = _fetchone_dict(cur)
        if row is None:
            raise ValueError(f"Tag {tag} not found.")
        return {"affected_sheets": row["affected_sheets"]}
    

    

