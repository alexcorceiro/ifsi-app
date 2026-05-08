from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from psycopg2.extras import Json , execute_values
from typing import Iterable

def _safe_colname(d) -> Optional[str]:
   
    name = getattr(d, "name", None)
    if isinstance(name, str) and name:
        return name
    try:
        # tuple-like
        if d and len(d) > 0 and isinstance(d[0], str) and d[0]:
            return d[0]
    except Exception:
        return None
    return None

def _safe_cols(cur) -> Optional[List[str]]:
    desc = getattr(cur, "description", None)
    if not desc:
        return None
    cols = []
    for d in desc:
        c = _safe_colname(d)
        if c:
            cols.append(c)
    return cols or None

def _fetchone_dict(cur) -> Optional[Dict[str, Any]]:
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row

    cols = _safe_cols(cur)
    if not cols:
        # fallback brut: évite tout crash
        return {"_row": row}
    return dict(zip(cols, row))

def _fetchall_dict(cur) -> List[Dict[str, Any]]:
    rows = cur.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows

    cols = _safe_cols(cur)
    if not cols:
        return [{"_row": r} for r in rows]
    return [dict(zip(cols, r)) for r in rows]

def _row_id(row) -> int:
    if not row:
        raise ValueError("RETURNING id vide ou invalide")

    if isinstance(row, dict):
        if "id" not in row:
            raise ValueError("RETURNING id manquant dans dict")
        return int(row["id"])

    # tuple/list
    try:
        return int(row[0])
    except Exception:
        raise ValueError(f"Impossible d'extraire id depuis row: {row}")

class RevisionSrsRepo:

    @staticmethod
    def create_flashcard(cur, payload: Dict[str, Any]) -> int:
        cur.execute(
            """
            INSERT INTO revision.flashcards (note_id, lesson_id, front_md, back_md, tags)
            VALUES (%s, %s, %s, %s, %s::text[])
            RETURNING id
            """,
            (
                payload.get("note_id"),
                payload.get("lesson_id"),
                payload["front_md"],
                payload["back_md"],
                payload.get("tags", []),
            ),
        )
        return _row_id(cur.fetchone())

    @staticmethod
    def get_flashcard(cur, flashcard_id: int) -> Optional[Dict[str, Any]]:
        cur.execute("SELECT * FROM revision.flashcards WHERE id=%s", (flashcard_id,))
        return _fetchone_dict(cur)

    @staticmethod
    def list_flashcards(
        cur,
        *,
        lesson_id: Optional[int],
        note_id: Optional[int],
        tag: Optional[str],
        limit: int,
        offset: int,
    ) -> List[Dict[str, Any]]:
        where = []
        params: List[Any] = []

        if lesson_id is not None:
            where.append("lesson_id=%s")
            params.append(lesson_id)

        if note_id is not None:
            where.append("note_id=%s")
            params.append(note_id)

        if tag:
            where.append("%s = ANY(tags)")
            params.append(tag)

        wsql = "WHERE " + " AND ".join(where) if where else ""
        params.extend([limit, offset])

        # ta table flashcards a created_at (pas forcément updated_at)
        cur.execute(
            f"""
            SELECT *
            FROM revision.flashcards
            {wsql}
            ORDER BY created_at DESC, id DESC
            LIMIT %s OFFSET %s
            """,
            tuple(params),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def update_flashcard(cur, flashcard_id: int, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        fields = []
        params: List[Any] = []

        for k in ("front_md", "back_md", "lesson_id", "note_id", "tags"):
            if k in payload and payload[k] is not None:
                if k == "tags":
                    fields.append("tags=%s::text[]")
                    params.append(payload[k])
                else:
                    fields.append(f"{k}=%s")
                    params.append(payload[k])

        if not fields:
            return None

        params.append(flashcard_id)
        cur.execute(
            f"""
            UPDATE revision.flashcards
            SET {", ".join(fields)}
            WHERE id=%s
            RETURNING *
            """,
            tuple(params),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def delete_flashcard(cur, flashcard_id: int) -> bool:
        cur.execute("DELETE FROM revision.flashcards WHERE id=%s RETURNING id", (flashcard_id,))
        return cur.fetchone() is not None
    
    @staticmethod
    def get_schedule(cur, user_id: int, flashcard_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT *
            FROM revision.srs_schedules
            WHERE user_id=%s AND flashcard_id=%s
            """,
            (user_id, flashcard_id),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def get_schedules_map(cur, user_id: int, flashcard_ids: List[int]) -> Dict[int, Dict[str, Any]]:
        if not flashcard_ids:
            return {}
        ids = sorted({int(x) for x in flashcard_ids})

        cur.execute("""
        SELECT * FROM revision.srs_schedules
                    WHERE user_id = %s
                    AND flashcard_id = ANY(%s) 
        """,(int(user_id), ids))
        rows = _fetchall_dict(cur)
        out: Dict[int, Dict[str, Any]] = {}
        for r in rows:
            out[int(r["flashcard_id"])] = r
        return out
    
    @staticmethod
    def upsert_schedule(
        cur,
        *,
        user_id: int,
        flashcard_id: int,
        interval_days: int,
        ease_factor: float,
        repetitions: int,
        due_at_iso: str,
    ) -> Dict[str, Any]:
        cur.execute(
            """
            INSERT INTO revision.srs_schedules
              (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at)
            VALUES
              (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (user_id, flashcard_id)
            DO UPDATE SET
              interval_days=EXCLUDED.interval_days,
              ease_factor=EXCLUDED.ease_factor,
              repetitions=EXCLUDED.repetitions,
              due_at=EXCLUDED.due_at,
              updated_at=NOW()
            RETURNING *
            """,
            (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at_iso),
        )
        row = _fetchone_dict(cur)
        if row is None:
            raise ValueError("upsert_schedule: aucune ligne retournée")
        return row

    @staticmethod
    def insert_review(cur, user_id: int, flashcard_id: int, quality: int, meta: Dict[str, Any]) -> int:
        cur.execute(
            """
            INSERT INTO revision.srs_reviews (user_id, flashcard_id, quality, meta)
            VALUES (%s, %s, %s, %s::jsonb)
            RETURNING id
            """,
            (user_id, flashcard_id, quality, Json(meta or {})),
        )
        return _row_id(cur.fetchone())

    @staticmethod
    def list_due(cur, user_id: int, limit: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
              f.*,
              s.interval_days, s.ease_factor, s.repetitions, s.due_at
            FROM revision.srs_schedules s
            JOIN revision.flashcards f ON f.id = s.flashcard_id
            WHERE s.user_id=%s AND s.due_at <= NOW()
            ORDER BY s.due_at ASC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return _fetchall_dict(cur)
    
    @staticmethod
    def list_due_full_ui(cur, user_id: int, limit: int = 20, reveal: bool = False):
        """
        Retourne les cartes dues + schedule (format UX).
        reveal=False => back_md NULL (anti-triche + perf).
        """
        select_back = "f.back_md" if reveal else "NULL::text AS back_md"

        cur.execute(
            f"""
            SELECT
              f.id AS flashcard_id,
              f.front_md,
              {select_back},
              s.interval_days,
              s.ease_factor,
              s.repetitions,
              s.due_at,
              s.updated_at
            FROM revision.srs_schedules s
            JOIN revision.flashcards f ON f.id = s.flashcard_id
            WHERE s.user_id = %s
              AND s.due_at <= NOW()
            ORDER BY s.due_at ASC, f.id ASC
            LIMIT %s
            """,
            (user_id, limit),
        )

        rows = cur.fetchall()
        return rows

    @staticmethod
    def stats_7d(cur, user_id: int) -> Dict[str, Any]:
        cur.execute(
            """
            SELECT
              COALESCE(COUNT(*), 0) AS reviews_7d,
              COALESCE(AVG(quality), 0) AS avg_quality_7d
            FROM revision.srs_reviews
            WHERE user_id=%s AND reviewed_at >= NOW() - INTERVAL '7 days'
            """,
            (user_id,),
        )
        row = _fetchone_dict(cur) or {}

        cur.execute(
            """
            SELECT COALESCE(COUNT(*), 0) AS due_now
            FROM revision.srs_schedules
            WHERE user_id=%s AND due_at <= NOW()
            """,
            (user_id,),
        )
        due = _fetchone_dict(cur) or {}

        return {
            "user_id": user_id,
            "due_now": int(due.get("due_now", 0)),
            "reviews_7d": int(row.get("reviews_7d", 0)),
            "avg_quality_7d": float(row.get("avg_quality_7d", 0)),
        }
    
    @staticmethod
    def list_flashcard_ids_generated_by_sheet(cur, sheet_id: int) -> list[int]:
        cur.execute("""
            SELECT id 
                    FROM revision.flashcards
                    WHERE source_type='revision_sheet' AND source_id=%s
                    ORDER BY id ASC
        """,(sheet_id, )),
        return[r[0] for r in cur.fetchall()]
    
    @staticmethod
    def upsert_flashcards_from_sheet_items(cur, sheet_id: int, items: list[dict]) -> list[int]:
        rows = []
        for it in items:
            item_id = int(it["id"])
            item_type = (it.get("item_type") or "").upper()
            title = (it.get("title") or "").strip()
            body = (it.get("body_md") or  "").strip()

            if not body:
                continue

            if item_type == "QA":
                front = title if title else "Question"
                back = body
            elif item_type == "DEFINITION":
                front = title if title else "Definition"
                back = body
            else: 
                continue

            rows.append((
                None,  # note_id
                None,  # lesson_id
                front,
                back,
                [],  # tags
                "revision_sheet",
                sheet_id,
                item_id
            ))

            if not rows:
                return []

            sql = """
            INSERT INTO revision.flashcards
            (note_id, lesson_id, front_md, back_md, tags, source_type, source_id, source_item_id)
            VALUES %s
            ON CONFLICT (source_type, source_id, source_item_id)
            WHERE source_type IS NOT NULL AND source_id IS NOT NULL AND source_item_id IS NOT NULL
            DO UPDATE SET
            front_md = EXCLUDED.front_md,
            back_md  = EXCLUDED.back_md
            RETURNING id
            """
            execute_values(cur, sql, rows, page_size=500)
            res = cur.fetchall()
            flashcard_ids = []
            for r in res:
                flashcard_ids.append(int(r["id"]) if isinstance(r, dict) else int(r[0]))
            return flashcard_ids





    @staticmethod
    def bulk_init_schedules(cur, user_id: int, flashcard_ids: List[int], due_now: bool = True) -> int:
        """
        Init “safe”:
        - insère uniquement les schedules manquants
        - ON CONFLICT DO NOTHING => created = rowcount
        """
        if not flashcard_ids:
            return 0

        due_expr = "NOW()" if due_now else "NOW() + INTERVAL '1 day'"

        cur.execute(
            f"""
            INSERT INTO revision.srs_schedules (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at)
            SELECT %s, f.id, 1, 2.5, 0, {due_expr}
            FROM revision.flashcards f
            WHERE f.id = ANY(%s)
            ON CONFLICT (user_id, flashcard_id) DO NOTHING
            """,
            (user_id, flashcard_ids),
        )
        return cur.rowcount
    
    @staticmethod
    def list_flashcard_ids_generated_by_sheet(cur, sheet_id: int) -> list[int]:
        cur.execute(
            """
            SELECT id
            FROM revision.flashcards
            WHERE source_type='revision_sheet' AND source_id=%s
            ORDER BY id ASC
            """,
            (sheet_id,),
        )
        return [r[0] for r in cur.fetchall()]
    
    @staticmethod
    def list_due_full(cur, user_id: int, limit: int, reveal: bool) -> List[Dict[str, Any]]:
        select_back = "f.back_md" if reveal else "NULL::text AS back_md"
        cur.execute(
            f"""
            SELECT
            f.id AS flashcard_id,
            f.front_md,
            {select_back},
            s.interval_days,
            s.ease_factor,
            s.repetitions,
            s.due_at
            FROM revision.srs_schedules s
            JOIN revision.flashcards f ON f.id = s.flashcard_id
            WHERE s.user_id=%s AND s.due_at <= NOW()
            ORDER BY s.due_at ASC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return cur.fetchall()
        
    @staticmethod
    def bulk_insert_reviews(cur, review_rows: List[Tuple[int, int, int, Dict[str, Any]]]) -> int:
        if not review_rows:
            return 0
        
        values = [
            (int(uid), int(fid), int(q), Json(meta or {}))
            for (uid, fid, q, meta) in review_rows
        ]

        cur.execute("""
            INSERT INTO revision.srs_reviews (user_id, flashcard_id, quality, meta)
                    VALUES (%s, %s, %s, %s::jsonb)
        """,values,)
        return len(values)
    
    @staticmethod
    def bulk_upsert_schedules(cur, schedule_rows: List[Tuple[int, int, int, float, int, str]]) -> List[Dict[str, Any]]:
       
        if not schedule_rows:
            return []

        
        args = []
        placeholders = []

        for (uid, fid, interval_days, ef, rep, due_at_iso) in schedule_rows:
            placeholders.append("(%s,%s,%s,%s,%s,%s::timestamptz)")
            args.extend([int(uid), int(fid), int(interval_days), float(ef), int(rep), due_at_iso])

        sql = f"""
            INSERT INTO revision.srs_schedules
              (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at)
            VALUES
              {", ".join(placeholders)}
            ON CONFLICT (user_id, flashcard_id)
            DO UPDATE SET
              interval_days = EXCLUDED.interval_days,
              ease_factor  = EXCLUDED.ease_factor,
              repetitions  = EXCLUDED.repetitions,
              due_at       = EXCLUDED.due_at,
              updated_at   = NOW()
            RETURNING *
        """

        cur.execute(sql, tuple(args))
        return _fetchall_dict(cur)
    
    @staticmethod
    def user_has_schedule(cur, user_id: int, flashcard_id: int) -> bool:
        cur.execute("""
            SELECT 1 FROM revision.srs_schedules
                    WHERE user_id = %s AND flashcard_id = %s
        """,(user_id, flashcard_id),)
        return cur.fetchone() is not None
    
    @staticmethod
    def get_flashcard_back(cur, flashcard_id: int) -> Optional[Dict[str, Any]]:
        cur.execute("""
            SELECT id AS flashcard_id, back_md
                    FROM revision.flashcards
                    WHERE id=%s
            """,(flashcard_id,),)
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {"flashcard_id": row[0], "back_md": row[1]}
    
    @staticmethod
    def list_due_ids(cur, user_id: int , limit: int = 20) -> list[int]:
        cur.execute("""
        SELECT s.flashcard_id
                    FROM revision.srs_schedules s
                    WHERE s.user_id=%s AND s.due_at <= NOW()
                    ORDER BY s.due_at ASC
                    LIMIT %s
        """,(user_id, limit),)
        rows = cur.fetchall() or []
        if rows and isinstance(rows[0], dict):
            return [int(r["flashcard_id"]) for r in rows]
        return [int(r[0]) for r in rows]
    
    @staticmethod
    def get_due_item_data(cur, user_id: int, flashcard_id: int) -> dict:
        cur.execute("""
        SELECT 
                    f.id AS flashcard_id,
                    f.front_md, 
                    s.interval_days,
                    s.ease_factor,
                    s.repetitions,
                    s.due_at,
                    s.updated_at
        FROM revision.flashcards f
                    JOIN revision.srs_schedules s
                    ON s.flashcard_id = f.id AND s.user_id=%s
                    WHERE f.id = %s
        """,(user_id, flashcard_id),)
        row = cur.fetchone()
        if row is None:
            raise ValueError("flashcard/schedule introuvable")
        if isinstance(row, dict):
            return row
        return {
            "flashcard_id": row[0],
            "front_md": row[1],
            "interval_days": row[2],
            "ease_factor": row[3],
            "repetitions": row[4],
            "due_at": row[5],
            "updated_at": row[6],
        }
    
    @staticmethod
    def get_flashcard_back(cur, flashcard_id: int) -> dict | None:
        cur.execute(
            """
            SELECT id AS flashcard_id, back_md
            FROM revision.flashcards
            WHERE id=%s
            """,
            (flashcard_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {"flashcard_id": row[0], "back_md": row[1]}
    
    @staticmethod
    def bulk_upsert_schedules_due_now(cur, user_id: int, flashcard_ids, now):
        flashcard_ids = list(flashcard_ids or [])
        if not flashcard_ids:
            return 0

        parts = []
        for fid in flashcard_ids:
            parts.append(
                cur.mogrify("(%s,%s,%s,%s,%s,%s)", (int(user_id), int(fid), 1, 2.5, 0, now)).decode("utf-8")
            )
        values_sql = ",".join(parts)

        sql = f"""
        INSERT INTO revision.srs_schedules
          (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at)
        VALUES {values_sql}
        ON CONFLICT (user_id, flashcard_id)
        DO UPDATE SET
          due_at = EXCLUDED.due_at,
          updated_at = NOW()
        """
        cur.execute(sql)
        return len(flashcard_ids)
         
    @staticmethod
    def bulk_upsert_schedules_due_now(cur, user_id: int, flashcard_ids: Iterable[int], now):
        flashcard_ids = list(flashcard_ids or [])
        if not flashcard_ids:
            return 0

        # IMPORTANT: mogrify construit des tuples SQL safe (paramétrés)
        values_sql_parts = []
        for fid in flashcard_ids:
            values_sql_parts.append(
                cur.mogrify("(%s,%s,%s,%s,%s,%s)", (int(user_id), int(fid), 1, 2.5, 0, now)).decode("utf-8")
            )
        values_sql = ",".join(values_sql_parts)

        sql = f"""
        INSERT INTO revision.srs_schedules
          (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at)
        VALUES {values_sql}
        ON CONFLICT (user_id, flashcard_id)
        DO UPDATE SET
          due_at = EXCLUDED.due_at,
          updated_at = NOW()
        """

        cur.execute(sql)
        return len(flashcard_ids)

    @staticmethod
    def count_due_now(cur, user_id: int) -> int:
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.srs_schedules
            WHERE user_id=%s AND due_at <= NOW()
            """,
            (int(user_id),),
        )
        return int(cur.fetchone()[0])