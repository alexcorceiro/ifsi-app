from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from psycopg2.extras import execute_values, Json


class SrsSessionRepo:
    @staticmethod
    def create_session(cur, session_id, user_id: int, limit_count: int, meta: Dict[str, Any]) -> None:
        cur.execute(
            """
            INSERT INTO revision.srs_sessions (id, user_id, status, limit_count, meta)
            VALUES (%s, %s, 'ACTIVE', %s, %s::jsonb)
            """,
            (str(session_id), user_id, limit_count, Json(meta or {})),
        )

    @staticmethod
    def bulk_insert_items(cur, session_id, flashcard_ids: List[int]) -> None:
        rows = [(str(session_id), i + 1, int(fid)) for i, fid in enumerate(flashcard_ids)]
        if not rows:
            return
        sql = """
        INSERT INTO revision.srs_session_items (session_id, position, flashcard_id)
        VALUES %s
        """
        execute_values(cur, sql, rows, page_size=500)

    @staticmethod
    def get_session(cur, session_id, user_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, user_id, status, limit_count, created_at, completed_at, meta
            FROM revision.srs_sessions
            WHERE id=%s AND user_id=%s
            """,
            (str(session_id), user_id),
        )
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {
            "id": row[0],
            "user_id": row[1],
            "status": row[2],
            "limit_count": row[3],
            "created_at": row[4],
            "completed_at": row[5],
            "meta": row[6],
        }

    @staticmethod
    def get_item_by_position(cur, session_id, position: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT session_id, position, flashcard_id, revealed_at, reviewed_at, review_id
            FROM revision.srs_session_items
            WHERE session_id=%s AND position=%s
            """,
            (str(session_id), position),
        )
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {
            "session_id": row[0],
            "position": row[1],
            "flashcard_id": row[2],
            "revealed_at": row[3],
            "reviewed_at": row[4],
            "review_id": row[5],
        }

    @staticmethod
    def get_item_by_flashcard(cur, session_id, flashcard_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT session_id, position, flashcard_id, revealed_at, reviewed_at, review_id
            FROM revision.srs_session_items
            WHERE session_id=%s AND flashcard_id=%s
            """,
            (str(session_id), flashcard_id),
        )
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {
            "session_id": row[0],
            "position": row[1],
            "flashcard_id": row[2],
            "revealed_at": row[3],
            "reviewed_at": row[4],
            "review_id": row[5],
        }

    @staticmethod
    def mark_revealed(cur, session_id, position: int) -> None:
        cur.execute(
            """
            UPDATE revision.srs_session_items
            SET revealed_at = COALESCE(revealed_at, NOW())
            WHERE session_id=%s AND position=%s
            """,
            (str(session_id), position),
        )

    @staticmethod
    def mark_reviewed(cur, session_id, position: int, review_id: int) -> None:
        cur.execute(
            """
            UPDATE revision.srs_session_items
            SET reviewed_at = NOW(),
                review_id = %s
            WHERE session_id=%s AND position=%s
            """,
            (review_id, str(session_id), position),
        )

    @staticmethod
    def count_items(cur, session_id) -> int:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.srs_session_items
            WHERE session_id=%s
            """,
            (str(session_id),),
        )
        return int(cur.fetchone()[0])

    @staticmethod
    def count_reviewed(cur, session_id) -> int:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.srs_session_items
            WHERE session_id=%s AND reviewed_at IS NOT NULL
            """,
            (str(session_id),),
        )
        return int(cur.fetchone()[0])

    @staticmethod
    def complete_session(cur, session_id) -> None:
        cur.execute(
            """
            UPDATE revision.srs_sessions
            SET status='COMPLETED', completed_at=NOW()
            WHERE id=%s
            """,
            (str(session_id),),
        )

    @staticmethod
    def abort_session(cur, session_id, user_id: int) -> None:
        cur.execute(
            """
            UPDATE revision.srs_sessions
            SET status='ABORTED', completed_at=NOW()
            WHERE id=%s AND user_id=%s AND status='ACTIVE'
            """,
            (str(session_id), user_id),
        )

    @staticmethod
    def next_unreviewed_position(cur, session_id) -> Optional[int]:
        cur.execute(
            """
            SELECT position
            FROM revision.srs_session_items
            WHERE session_id=%s AND reviewed_at IS NULL
            ORDER BY position ASC
            LIMIT 1
            """,
            (str(session_id),),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return int(row["position"]) if isinstance(row, dict) else int(row[0])

    @staticmethod
    def list_history(cur, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, status, limit_count, created_at, completed_at, meta
            FROM revision.srs_sessions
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
        out = []
        for r in rows:
            out.append({
                "id": r[0],
                "status": r[1],
                "limit_count": r[2],
                "created_at": r[3],
                "completed_at": r[4],
                "meta": r[5],
            })
        return out
    
    @staticmethod
    def find_active_session_id(cur, user_id: int):
        cur.execute(
            """
            SELECT id
            FROM revision.srs_sessions
            WHERE user_id=%s AND status='ACTIVE'
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (user_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return row["id"] if isinstance(row, dict) else row[0]
    
    @staticmethod
    def set_status_active(cur, session_id, user_id: int) -> None:
        cur.execute(
            """
            UPDATE revision.srs_sessions
            SET status='ACTIVE', completed_at=NULL
            WHERE id=%s AND user_id=%s
            """,
            (str(session_id), user_id),
        )


    @staticmethod
    def find_active_session_id_for_update(cur, user_id: int):
        cur.execute("""
        SELECT id
            FROM revision.srs_sessions
                    WHERE user_id = %s AND status='ACTIVE'
                    ORDER BY created_at DESC
                    LIMIT 1
                    FOR UPDATE
        """,(user_id,),)
        row = cur.fetchone()
        if row is None:
            return None
        return row["id"] if isinstance(row, dict) else row[0]
    
    @staticmethod
    def abort_active_session(cur, session_id, user_id: int) -> None:
        cur.execute("""
        UPDATE revision.srs_sessions
            SET status='ABORTED', completed_at=NOW()
            WHERE id=%s AND user_id=%s AND status='ACTIVE'
        """,(str(session_id), user_id))

    @staticmethod
    def lock_user_session(cur, user_id: int) -> None:
        cur.execute("""
        SELECT pg_advisory_xact_lock(%s);
        """,(int(user_id),))

    @staticmethod
    def expire_old_active_sessions(cur, user_id: int, max_age_seconds: int) -> int:
        cur.execute("""
            UPDATE revision.srs_sessions
                    SET status= 'ABORTED', completed_at=NOW()
                    WHERE user_id=%s
                    AND status='ACTIVE'
                    AND created_at < NOW() - (%s * INTERVAL '1 second')
        """,(user_id, int(max_age_seconds)),)
        return int(cur.rowcount or 0)
    
    @staticmethod
    def get_summary_base(cur, session_id, user_id: int) -> Optional[Dict[str, Any]]:
        cur.execute("""
        SELECT  id, user_id, status, limit_count, created_at, completed_at, meta
                    FROM revision.srs_sessions
                    WHERE id=%s AND user_id=%s
        """,(str(session_id), user_id),)
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {
            "id": row[0],
            "user_id": row[1],
            "status": row[2],
            "limit_count": row[3],
            "created_at": row[4],
            "completed_at": row[5],
            "meta": row[6],
        }
    
    @staticmethod
    def get_summary_stats(cur, session_id, user_id: int) -> Dict[str, Any]:
        cur.execute("""
        SELECT COUNT(*)::int AS total,
                    COUNT(reviewed_at)::int AS reviewed
                    FROM revision.srs_session_items
                    WHERE session_id=%s
        """,(str(session_id),),)
        row = cur.fetchone()
        total = int(row["total"]) if isinstance(row, dict) else int(row[0])
        reviewed = int(row["reviewed"]) if isinstance(row, dict) else int(row[1])

        cur.execute(
            """
            SELECT COALESCE(AVG(r.quality), 0)::float
            FROM revision.srs_session_items i
            JOIN revision.srs_reviews r ON r.id = i.review_id
            WHERE i.session_id=%s AND r.user_id=%s
            """,
            (str(session_id), user_id),
        )
        avgq = float(cur.fetchone()[0])

        cur.execute(
            """
            SELECT r.quality::int, COUNT(*)::int
            FROM revision.srs_session_items i
            JOIN revision.srs_reviews r ON r.id = i.review_id
            WHERE i.session_id=%s AND r.user_id=%s
            GROUP BY r.quality
            ORDER BY r.quality
            """,
            (str(session_id), user_id),
        )
        rows = cur.fetchall() or []
        dist = {str(k): 0 for k in range(0, 6)}
        for q, c in rows:
            dist[str(int(q))] = int(c)

        return {
            "total": total,
            "reviewed": reviewed,
            "avg_quality": avgq,
            "quality_dist": dist,
        }
    
    @staticmethod
    def set_completed(cur, session_id, user_id: int) -> None:
        cur.execute("""
        UPDATE revision.srs_sessions
                    SET status='COMPLETED', completed_at=NOW()
                    WHERE id=%s AND user_id=%s AND status='ACTIVE'
        """,(str(session_id), user_id),)

    @staticmethod
    def any_active(cur, session_id, user_id: int) -> bool:
        cur.execute("""
            SELECT 1 FROM revision.srs_sessions
                    WHERE id=%s AND user_id=%s AND status='ACTIVE'
        """,(str(session_id), user_id),)
        return cur.fetchone() is not None