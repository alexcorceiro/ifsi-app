from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from psycopg2.extras import Json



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



class RevisionRepo: 


    @staticmethod
    def create_sheet(cur, payload: dict) -> int:
        cur.execute(
            """
            INSERT INTO revision.revision_sheets
              (course_id, version_id, target_type, target_id, title, status, content_md)
            VALUES
              (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                payload.get("course_id"),
                payload.get("version_id"),
                payload.get("target_type"),
                payload.get("target_id"),
                payload["title"],
                payload.get("status", "DRAFT"),
                payload.get("content_md"),
            ),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("create_sheet: RETURNING id vide")
        return row["id"] if isinstance(row, dict) else row[0]
    

    @staticmethod
    def sheet_exists(cur, sheet_id: int) -> bool:
        """
        Vérifie si une fiche existe dans revision.revision_sheets.

        :param cur: cursor psycopg2
        :param sheet_id: ID de la fiche
        :return: True si existe, sinon False
        """
        try:
            sheet_id = int(sheet_id)
        except (TypeError, ValueError):
            return False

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
    def get_sheet(cur, sheet_id: int):
        cur.execute(
            "SELECT * FROM revision.revision_sheets WHERE id=%s",
            (sheet_id,),
        )
        return _fetchone_dict(cur)
    
    @staticmethod
    def get_sheet_items(cur, sheet_id: int):
        cur.execute(
            """
            SELECT id, item_type, position, title, body_md
            FROM revision.revision_sheet_items
            WHERE sheet_id=%s
            ORDER BY position ASC, id ASC
            """,
            (int(sheet_id),),
        )
        return cur.fetchall() or []
    @staticmethod
    def list_sheets(
        cur,
        *,
        course_id: Optional[int] = None,
        version_id: Optional[int] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        where: List[str] = []
        params: List[Any] = []

        if course_id is not None:
            where.append("course_id=%s")
            params.append(course_id)

        if version_id is not None:
            where.append("version_id=%s")
            params.append(version_id)

        if target_type is not None:
            where.append("target_type=%s")
            params.append(target_type)

        if target_id is not None:
            where.append("target_id=%s")
            params.append(target_id)

        if status is not None:
            where.append("status=%s")
            params.append(status)

        wsql = ("WHERE " + " AND ".join(where)) if where else ""
        limit = max(1, min(int(limit), 200))
        offset = max(0, int(offset))

        cur.execute(
            f"""
            SELECT *
            FROM revision.revision_sheets
            {wsql}
            ORDER BY updated_at DESC, id DESC
            LIMIT %s OFFSET %s
            """,
            tuple(params + [limit, offset]),
        )

        return _fetchall_dict(cur)

    
    @staticmethod
    def update_sheet(cur, sheet_id: int, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        fields: List[str] = []
        params: List[Any] = []

        # champs autorisés
        for k in ("title", "status", "content_md", "course_id", "version_id", "target_type", "target_id"):
            if k in payload and payload[k] is not None:
                fields.append(f"{k}=%s")
                params.append(payload[k])

        if not fields:
            return None

        params.append(sheet_id)

        # ✅ IMPORTANT: "SET " + " , ".join(...) avec espaces
        sql = f"""
            UPDATE revision.revision_sheets
            SET {", ".join(fields)}
            WHERE id=%s
            RETURNING *
        """

        cur.execute(sql, tuple(params))
        return _fetchone_dict(cur)
    
    @staticmethod
    def delete_sheet(cur, sheet_id: int) -> bool:
        cur.execute("DELETE FROM revision.revision_sheets WHERE id=%s RETURNING id",(sheet_id,))
        return cur.fetchone() is not None
    @staticmethod
    def create_item(cur, payload: Dict[str, Any]) -> int:
        cur.execute("""
            INSERT INTO revision.revision_sheet_items
              (sheet_id, item_type, position, title, body_md, source_id, page_start, page_end)
            VALUES
              (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                payload["sheet_id"],
                payload.get("item_type", "BULLET"),
                payload.get("position", 1),
                payload.get("title"),
                payload["body_md"],
                payload.get("source_id"),
                payload.get("page_start"),
                payload.get("page_end"),
            ),
        )
        return _row_id(cur.fetchone())
    @staticmethod
    def list_items(cur, sheet_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT *
            FROM revision.revision_sheet_items
            WHERE sheet_id=%s
            ORDER BY position ASC, id ASC
            """,
            (sheet_id,),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def delete_item(cur, item_id: int) -> bool:
        cur.execute("DELETE FROM revision.revision_sheet_items WHERE id=%s RETURNING id", (item_id,))
        return cur.fetchone() is not None
    
    @staticmethod
    def create_note(cur, payload: Dict[str, Any]) -> int:
        cur.execute(
            """
            INSERT INTO revision.notes
              (owner_id, ue_id, lesson_id, title, content_md, is_ai_generated, sources)
            VALUES
              (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                payload.get("owner_id"),
                payload.get("ue_id"),
                payload.get("lesson_id"),
                payload["title"],
                payload["content_md"],
                bool(payload.get("is_ai_generated", False)),
                Json(payload.get("sources", [])),
            ),
        )
        return _row_id(cur.fetchone())
    
    @staticmethod
    def create_asset(cur, payload: Dict[str, Any]) -> int:
        """
        Insère un asset (image) positionné sur une fiche.
        - sheet_id obligatoire
        - asset_type obligatoire (ex: 'IMAGE')
        - source_id OU file_url
        - anchor: 'PAGE' | 'ITEM' | 'ABSOLUTE'
        - anchor_item_id si anchor='ITEM'
        - meta stocké en JSONB
        """
        cur.execute(
            """
            INSERT INTO revision.sheet_assets
              (sheet_id, asset_type, source_id, file_url,
               anchor, anchor_item_id,
               page_no, x, y, w, h, z_index,
               caption_md, meta)
            VALUES
              (%s, %s, %s, %s,
               %s, %s,
               %s, %s, %s, %s, %s, %s,
               %s, %s)
            RETURNING id
            """,
            (
                payload["sheet_id"],
                payload.get("asset_type", "IMAGE"),
                payload.get("source_id"),
                payload.get("file_url"),
                payload.get("anchor", "PAGE"),
                payload.get("anchor_item_id"),
                payload.get("page_no", 1),
                payload.get("x", 0),
                payload.get("y", 0),
                payload.get("w", 100),
                payload.get("h", 100),
                payload.get("z_index", 0),
                payload.get("caption_md"),
                Json(payload.get("meta") or {}),
            ),
        )
        return _row_id(cur.fetchone())
    
    @staticmethod
    def list_assets(cur, sheet_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
              id,
              sheet_id,
              asset_type,
              source_id,
              file_url,
              anchor,
              anchor_item_id,
              page_no,
              x, y, w, h,
              z_index,
              caption_md,
              meta,
              created_at
            FROM revision.sheet_assets
            WHERE sheet_id=%s
            ORDER BY page_no ASC, z_index ASC, id ASC
            """,
            (sheet_id,),
        )
        return _fetchall_dict(cur)
    
    @staticmethod
    def delete_asset(cur, asset_id: int) -> bool:
        cur.execute(
            """
            DELETE FROM revision.sheet_assets
            WHERE id=%s
            RETURNING id
            """,
            (asset_id,),
        )
        return cur.fetchone() is not None
    
    @staticmethod
    def list_item_ids_by_sheet(cur, sheet_id: int) -> List[int]:
        cur.execute(" SELECT id FROM revision.revision_sheet_items WHERE sheet_id=%s",
                    (sheet_id,),)
        return [r[0] for r in cur.fetchall()]
    
    @staticmethod
    def reorder_items(cur, sheet_id: int, moves: List[Dict[str, Any]]) -> int:
         if not moves:
            return 0

         allowed = set(RevisionRepo.list_item_ids_by_sheet(cur, sheet_id))
         for m in moves:
            if int(m["item_id"]) not in allowed:
                raise ValueError(f"item_id {m['item_id']} n'appartient pas à sheet_id={sheet_id}")

         cur.executemany(
            """
            UPDATE revision.revision_sheet_items
            SET position=%s
            WHERE id=%s AND sheet_id=%s
            """,
            [(int(m["position"]), int(m["item_id"]), int(sheet_id)) for m in moves],
        )

         cur.execute(
            "UPDATE revision.revision_sheets SET updated_at=NOW() WHERE id=%s",
            (sheet_id,),
        )

         return len(moves)
    
    @staticmethod
    def list_item_ids_by_sheet(cur, sheet_id: int) -> List[int]:
        cur.execute("SELECT id FROM revision.revision_sheet_items WHERE sheet_id=%s",
                    (sheet_id,),)
        return [r[0] for r in cur.fetchall()]
    
    @staticmethod
    def bulk_update_items(cur, sheet_id: int, updates: List[Dict[str, Any]]) -> int:
        if not updates:
            return 0
        
        allowed = set(RevisionRepo.list_item_ids_by_sheet(cur, sheet_id))
        for u in updates:
            if int(u["id"]) not in allowed:
                raise ValueError(f"item_id {u['id']} n'appartient pas a sheet_id={sheet_id}")
            
        updated_count= 0
        for u in updates:
            fields = []
            params: List[Any] = []

            if u.get("item_type") is not None:
                fields.append("item_type=%s")
                params.append(u["item_type"])

            if u.get("title") is not None:
                fields.append("title=%s")
                params.append(u["title"])

            if u.get("body_md") is not None:
                fields.append("body_md=%s")
                params.append(u["body_md"])

            if u.get("position") is not None:
                fields.append("position=%s")
                params.append(int(u["position"]))

            if not fields:
                continue

            params.extend([int(u["id"]), int(sheet_id)])

            cur.execute(
                f"""
                UPDATE revision.revision_sheet_items
                SET {", ".join(fields)}
                WHERE id=%s AND sheet_id=%s
                RETURNING id
                """,
                tuple(params),
            )

            if cur.fetchone() is not None:
                updated_count += 1

        cur.execute(
            """
            UPDATE revision.revision_sheets
            SET updated_at = NOW()
            WHERE id=%s
            """,
            (sheet_id,),
        )

        return updated_count
    
    @staticmethod
    def list_sheet_items_for_generate(cur, sheet_id: int) -> List[Dict[str, Any]]:
        cur.execute("""
            SELECT id, item_type, COALESCE(title, '') AS title , body_md, position
                    FROM revision.revision_sheet_items
                    WHERE sheet_id=%s
                    ORDER BY position ASC , id ASC
        """,(sheet_id,))
        return _fetchall_dict(cur)
    
    @staticmethod
    def flashcard_exists_by_source(cur, source_type: str, source_id: int, source_item_id: int) -> bool:
        cur.execute("""
              SELECT 1 FROM revision.flashcards
                    WHERE source_type=%s AND source_id=%s AND source_item_id=%s
                    LIMIT 1
        """, (source_type, source_id, source_item_id))
        return cur.fetchone() is not None
    
    @staticmethod
    def create_flashcard_generated(cur, payload: Dict[str, Any]) -> int:
        cur.execute("""
            INSERT INTO revision.flashcards (note_id, lesson_id, front_md, back_md, tags, source_type, source_id, source_item_id)
            VALUES (%s, %s, %s, %s, %s::text[], %s, %s, %s)
            RETURNING id
        """, (
            payload.get("note_id"),
            payload.get("lesson_id"),
            payload["front_md"],
            payload["back_md"],
            payload.get("tags", []),
            payload.get("source_type"),
            payload.get("source_id"),
            payload.get("source_item_id"),
        ))
        row = cur.fetchone()
        return int(row[0])
    
    @staticmethod
    def delete_flashcards_generated_by_sheet(cur, sheet_id: int) -> int:
        cur.execute("""
            DELETE FROM revision.flashcards
                    WHERE source_type='revision_sheet' AND source_id=%s
                    RETURNING id
        """,(sheet_id, ),)
        rows = cur.fetchall()
        return len(rows) if rows else 0
    
    @staticmethod
    def list_generated_flashcards_by_sheet(
        cur,
        sheet_id: int,
        limit: int,
        offset: int,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
            id,
            front_md,
            back_md,
            tags,
            source_type,
            source_id,
            source_item_id,
            created_at
            FROM revision.flashcards
            WHERE source_type='revision_sheet' AND source_id=%s
            ORDER BY id ASC
            LIMIT %s OFFSET %s
            """,
            (sheet_id, limit, offset),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def count_generated_flashcards_by_sheet(cur, sheet_id: int) -> int:
        cur.execute(
            """
            SELECT COUNT(*) AS n
            FROM revision.flashcards
            WHERE source_type='revision_sheet' AND source_id=%s
            """,
            (sheet_id,),
        )
        row = cur.fetchone()
        return int(row[0]) if row else 0
    
    @staticmethod
    def upsert_flashcards_from_sheet(cur, sheet_id: int, items_rows: List[Tuple[int, str, str]]):
        if not items_rows:
            return []

        # 1) construire VALUES table (safe)
        parts = []
        for item_id, front_md, back_md in items_rows:
            parts.append(
                cur.mogrify(
                    "(%s,%s,%s,%s,%s)",
                    ("revision_sheet", int(sheet_id), int(item_id), front_md, back_md),
                ).decode("utf-8")
            )
        values_sql = ",".join(parts)

        # 2) UPDATE existants + récupérer ids
        update_sql = f"""
        WITH src(source_type, source_id, source_item_id, front_md, back_md) AS (
          VALUES {values_sql}
        ),
        updated AS (
          UPDATE revision.flashcards f
          SET front_md = src.front_md,
              back_md  = src.back_md
          FROM src
          WHERE f.source_type = src.source_type
            AND f.source_id = src.source_id
            AND f.source_item_id = src.source_item_id
          RETURNING f.id
        )
        SELECT id FROM updated;
        """
        cur.execute(update_sql)
        updated_rows = cur.fetchall() or []
        updated_ids = [int(r["id"]) for r in updated_rows] if updated_rows and isinstance(updated_rows[0], dict) else [int(r[0]) for r in updated_rows]

        # 3) INSERT manquants + récupérer ids
        insert_sql = f"""
        WITH src(source_type, source_id, source_item_id, front_md, back_md) AS (
          VALUES {values_sql}
        ),
        inserted AS (
          INSERT INTO revision.flashcards (source_type, source_id, source_item_id, front_md, back_md)
          SELECT src.source_type, src.source_id, src.source_item_id, src.front_md, src.back_md
          FROM src
          WHERE NOT EXISTS (
            SELECT 1
            FROM revision.flashcards f
            WHERE f.source_type = src.source_type
              AND f.source_id = src.source_id
              AND f.source_item_id = src.source_item_id
          )
          RETURNING id
        )
        SELECT id FROM inserted;
        """
        cur.execute(insert_sql)
        inserted_rows = cur.fetchall() or []
        inserted_ids = [int(r["id"]) for r in inserted_rows] if inserted_rows and isinstance(inserted_rows[0], dict) else [int(r[0]) for r in inserted_rows]

        return updated_ids + inserted_ids
    
    @staticmethod
    def delete_flashcards_generated_by_sheet(cur, sheet_id: int) -> int:
        cur.execute(
            """
            DELETE FROM revision.flashcards
            WHERE source_type='revision_sheet' AND source_id=%s
            RETURNING id
            """,
            (sheet_id,),
        )
        rows = cur.fetchall()
        return len(rows) if rows else 0
    
# =========================
    # Tags
# =========================

    @staticmethod
    def update_sheet_tags(cur, sheet_id: int , tags: List[str]) -> Dict[str, Any]:
        norm = []
        seen = set()
        for t in (tags or []):
            if t is None:
                continue
            s = str(t).strip().lower()
            if not s:
                continue
            if s in seen:
                continue
            seen.add(s)
            norm.append(s)

        cur.execute("""
            UPDATE revision.revision_sheets
                    SET tags=%s , updated_at=NOW()
                    WHERE id=%s
                    RETURNING id , tags
        """,(norm, sheet_id),)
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
        q = (q or "").strip().lower()
        limit = max(1, min(int(limit), 50))

        fav_sql = ""
        params = [q, limit]

        if favorite_only:
            fav_sql = (
                "AND EXISTS (SELECT 1 FROM revision.user_favorites f "
                "WHERE f.sheet_id = s.id AND f.user_id = %s)"
            )
            params = [q, user_id, limit]

        cur.execute(
            f"""
            SELECT
            t.tag AS tag,
            COUNT(*)::int AS count
            FROM revision.revision_sheets s
            CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
            WHERE t.tag IS NOT NULL
            AND t.tag <> ''
            AND lower(t.tag) LIKE ('%%' || %s || '%%')
            {fav_sql}
            GROUP BY t.tag
            ORDER BY COUNT(*) DESC, t.tag ASC
            LIMIT %s
            """,
            tuple(params),
        )
        return _fetchall_dict(cur)

    # =========================
    # Search
    # =========================
    @staticmethod
    def search_revision(
        cur,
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
    ) -> Tuple[int, List[Dict[str, Any]]]:
        q = (q or "").strip()
        if not q:
            return 0, []

        # normalisation tags
        tags_norm: List[str] = []
        if tags:
            seen = set()
            for t in tags:
                if t is None:
                    continue
                s = str(t).strip().lower()
                if not s or s in seen:
                    continue
                seen.add(s)
                tags_norm.append(s)

        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))

        # --- tri / ordre whitelist SAFE ---
        sort = (sort or "rank").strip().lower()
        order = (order or "desc").strip().lower()
        if order not in ("asc", "desc"):
            order = "desc"

        order_by_sql = "rank DESC, updated_at DESC NULLS LAST, sheet_id DESC, item_id DESC NULLS LAST"
        if sort == "updated_at":
            nulls = "NULLS LAST" if order == "desc" else "NULLS FIRST"
            order_by_sql = f"updated_at {order} {nulls}, rank DESC, sheet_id DESC, item_id DESC NULLS LAST"
        elif sort == "title":
            order_by_sql = f"title {order}, rank DESC, updated_at DESC NULLS LAST, sheet_id DESC, item_id DESC NULLS LAST"
        else:
            sort = "rank"
            order = "desc"
            order_by_sql = "rank DESC, updated_at DESC NULLS LAST, sheet_id DESC, item_id DESC NULLS LAST"

        # filtres sur sheets
        where_sheet: List[str] = []
        params_sheet: List[Any] = []

        if status is not None:
            where_sheet.append("s.status=%s")
            params_sheet.append(status)
        if target_type is not None:
            where_sheet.append("s.target_type=%s")
            params_sheet.append(target_type)
        if target_id is not None:
            where_sheet.append("s.target_id=%s")
            params_sheet.append(int(target_id))
        if tags_norm:
            where_sheet.append("s.tags @> %s")
            params_sheet.append(tags_norm)

        w_sheet_sql = (" AND " + " AND ".join(where_sheet)) if where_sheet else ""

        # --- favorite_only fragments (TOUJOURS définis) ---
        fav_only_sql = ""  # query hits (alias f)
        fav_only_total_sql = ""  # query total (sans alias f)
        total_params = [q] + params_sheet

        if favorite_only:
            fav_only_sql = " AND f.sheet_id IS NOT NULL"
            fav_only_total_sql = (
                " AND EXISTS (SELECT 1 FROM revision.user_favorites f "
                "WHERE f.sheet_id = s.id AND f.user_id = %s)"
            )
            # fragment injecté 2 fois -> user_id 2 fois
            total_params = [q] + params_sheet + [user_id, user_id]

        # 1) total
        cur.execute(
            f"""
            WITH q AS (SELECT plainto_tsquery('french', %s) AS tsq),
            sheet_hits AS (
              SELECT s.id
              FROM revision.revision_sheets s, q
              WHERE to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')) @@ q.tsq
              {w_sheet_sql}
              {fav_only_total_sql}
            ),
            item_hits AS (
              SELECT i.id
              FROM revision.revision_sheet_items i
              JOIN revision.revision_sheets s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
              {w_sheet_sql}
              {fav_only_total_sql}
            )
            SELECT (SELECT COUNT(*) FROM sheet_hits) + (SELECT COUNT(*) FROM item_hits) AS total
            """,
            tuple(total_params),
        )
        total_row = cur.fetchone()
        total = int(total_row[0] if total_row else 0)

        # 2) hits
        headline_opts = (
            "StartSel=<mark>, StopSel=</mark>, MaxFragments=2, "
            "FragmentDelimiter= … , MaxWords=18, MinWords=8"
        )

        cur.execute(
            f"""
            WITH q AS (SELECT plainto_tsquery('french', %s) AS tsq),

            sheet_hits AS (
              SELECT
                'sheet'::text AS hit_type,
                s.id AS sheet_id,
                NULL::int AS item_id,
                s.title AS title,
                ts_headline('french', COALESCE(s.content_md,''), q.tsq, %s) AS snippet,
                ts_rank_cd(to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')), q.tsq) AS rank,
                s.updated_at AS updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                COALESCE(f.sheet_id IS NOT NULL, false) AS is_favorite
              FROM revision.revision_sheets s
              LEFT JOIN revision.user_favorites f
                ON f.sheet_id = s.id AND f.user_id = %s
              , q
              WHERE to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')) @@ q.tsq
              {w_sheet_sql}
              {fav_only_sql}
            ),

            item_hits AS (
              SELECT
                'item'::text AS hit_type,
                s.id AS sheet_id,
                i.id AS item_id,
                COALESCE(i.title, s.title) AS title,
                ts_headline('french', COALESCE(i.body_md,''), q.tsq, %s) AS snippet,
                ts_rank_cd(to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')), q.tsq) AS rank,
                s.updated_at AS updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                COALESCE(f.sheet_id IS NOT NULL, false) AS is_favorite
              FROM revision.revision_sheet_items i
              JOIN revision.revision_sheets s ON s.id=i.sheet_id
              LEFT JOIN revision.user_favorites f
                ON f.sheet_id = s.id AND f.user_id = %s
              CROSS JOIN q
              WHERE to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
              {w_sheet_sql}
              {fav_only_sql}
            )

            SELECT *
            FROM (
              SELECT * FROM sheet_hits
              UNION ALL
              SELECT * FROM item_hits
            ) hits
            ORDER BY {order_by_sql}
            LIMIT %s OFFSET %s
            """,
            tuple([q, headline_opts, user_id, headline_opts, user_id] + params_sheet + [limit, offset]),
        )

        hits = _fetchall_dict(cur)
        for h in hits:
            if not (h.get("snippet") or "").strip():
                h["snippet"] = h.get("title") or ""
            h["tags"] = list(h.get("tags") or [])
            h["rank"] = float(h.get("rank") or 0.0)
            h["is_favorite"] = bool(h.get("is_favorite") or False)

        return total, hits
    
    @staticmethod
    def get_search_scope(
        cur,
        *,
        q: str,
        tags: Optional[List[str]] = None,
        status: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[int] = None,
        top_tags_limit: int = 20,
    ) -> Dict[str, Any]:
        q = (q or "").strip()

        tags_norm: List[str] = []
        if tags:
            seen = set()
            for t in tags:
                if t is None:
                    continue
                s = str(t).strip().lower()
                if not s or s in seen:
                    continue
                seen.add(s)
                tags_norm.append(s)

        top_tags_limit = max(1, min(int(top_tags_limit), 50))

        where_sheet: List[str] = []
        params_sheet: List[Any] = []

        if status is not None:
            where_sheet.append("s.status=%s")
            params_sheet.append(status)
        if target_type is not None:
            where_sheet.append("s.target_type=%s")
            params_sheet.append(target_type)
        if target_id is not None:
            where_sheet.append("s.target_id=%s")
            params_sheet.append(int(target_id))
        if tags_norm:
            where_sheet.append("s.tags @> %s")
            params_sheet.append(tags_norm)

        w_sheet_sql = (" AND " + " AND ".join(where_sheet)) if where_sheet else ""

        cur.execute(
            f"""
            WITH
            q AS (
              SELECT CASE WHEN %s = '' THEN NULL ELSE plainto_tsquery('french', %s) END AS tsq
            ),
            matched_sheet_ids AS (
              -- si q est vide : toutes les fiches
              SELECT s.id AS sheet_id
              FROM revision.revision_sheets s, q
              WHERE q.tsq IS NULL

              UNION

              -- match directement sur la fiche
              SELECT s.id AS sheet_id
              FROM revision.revision_sheets s, q
              WHERE q.tsq IS NOT NULL
                AND to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')) @@ q.tsq

              UNION

              -- match sur les items
              SELECT i.sheet_id AS sheet_id
              FROM revision.revision_sheet_items i
              JOIN revision.revision_sheets s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE q.tsq IS NOT NULL
                AND to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
            ),
            base_sheets AS (
              SELECT s.*
              FROM revision.revision_sheets s
              JOIN (SELECT DISTINCT sheet_id FROM matched_sheet_ids) m
                ON m.sheet_id = s.id
              WHERE 1=1
              {w_sheet_sql}
            ),
            items_matched AS (
              SELECT i.id
              FROM revision.revision_sheet_items i
              JOIN base_sheets s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE q.tsq IS NULL
                 OR to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
            ),
            counts_status AS (
              SELECT s.status AS key, COUNT(*)::int AS count
              FROM base_sheets s
              GROUP BY s.status
              ORDER BY COUNT(*) DESC, s.status ASC
            ),
            counts_target AS (
              SELECT COALESCE(s.target_type,'') AS key, COUNT(*)::int AS count
              FROM base_sheets s
              GROUP BY COALESCE(s.target_type,'')
              ORDER BY COUNT(*) DESC, key ASC
            ),
            tags_agg AS (
              SELECT t.tag AS key, COUNT(*)::int AS count
              FROM (
                SELECT UNNEST(COALESCE(s.tags, ARRAY[]::text[])) AS tag
                FROM base_sheets s
              ) t
              WHERE t.tag IS NOT NULL AND t.tag <> ''
              GROUP BY t.tag
              ORDER BY COUNT(*) DESC, t.tag ASC
              LIMIT %s
            )
            SELECT
              (SELECT COUNT(*)::int FROM base_sheets) AS total_sheets,
              (SELECT COUNT(*)::int FROM items_matched) AS total_items,
              COALESCE((SELECT json_agg(row_to_json(counts_status)) FROM counts_status), '[]'::json) AS counts_by_status,
              COALESCE((SELECT json_agg(row_to_json(counts_target)) FROM counts_target), '[]'::json) AS counts_by_target_type,
              COALESCE((SELECT json_agg(row_to_json(tags_agg)) FROM tags_agg), '[]'::json) AS top_tags
            """,
            tuple([q, q] + params_sheet + [top_tags_limit]),
        )

        row = cur.fetchone()
        if isinstance(row, dict):
            return row

        return {
            "total_sheets": int(row[0] or 0),
            "total_items": int(row[1] or 0),
            "counts_by_status": row[2] or [],
            "counts_by_target_type": row[3] or [],
            "top_tags": row[4] or [],
        }
    
    @staticmethod
    def get_search_scope_v2(
        cur,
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
        q = (q or "").strip()

        tags_norm: List[str] = []
        if tags:
            seen = set()
            for t in tags:
                if t is None:
                    continue
                s = str(t).strip().lower()
                if not s or s in seen:
                    continue
                seen.add(s)
                tags_norm.append(s)

        top_tags_limit = max(1, min(int(top_tags_limit), 50))
        mode = (mode or "strict").strip().lower()
        if mode not in ("strict", "exclude_self"):
            mode = "strict"

        def _build_sheet_filters(exclude: Optional[str]) ->  List[str, Any]:
            where: List[str] = []
            params: List[Any] = []

            if exclude != "status" and status is not None:
                where.append("s.status=%s")
                params.append(status)

            if exclude != "target_type" and target_type is not None:
                where.append("s.target_type=%s")
                params.append(target_type)

            if target_id is not None:
                where.append("s.target_id=%s")
                params.append(int(target_id))

            if exclude != "tags" and tags_norm:
                where.append("s.tags @> %s")
                params.append(tags_norm)

            # favorite_only → filtre sheet
            if favorite_only:
                where.append(
                    "EXISTS (SELECT 1 FROM revision.user_favorites f "
                    "WHERE f.sheet_id = s.id AND f.user_id = %s)"
                )
                params.append(int(user_id))

            sql = (" AND " + " AND ".join(where)) if where else ""
            return sql, params

        w_all, p_all = _build_sheet_filters(exclude=None)
        w_no_status, p_no_status = _build_sheet_filters(exclude="status")
        w_no_target, p_no_target = _build_sheet_filters(exclude="target_type")
        w_no_tags, p_no_tags = _build_sheet_filters(exclude="tags")

        if mode == "strict":
            w_no_status, p_no_status = w_all, p_all
            w_no_target, p_no_target = w_all, p_all
            w_no_tags, p_no_tags = w_all, p_all

        cur.execute(
            f"""
            WITH
            q AS (
              SELECT CASE WHEN %s = '' THEN NULL ELSE plainto_tsquery('french', %s) END AS tsq
            ),
            matched_sheet_ids AS (
              SELECT s.id AS sheet_id
              FROM revision.revision_sheets s, q
              WHERE q.tsq IS NULL

              UNION

              SELECT s.id AS sheet_id
              FROM revision.revision_sheets s, q
              WHERE q.tsq IS NOT NULL
                AND to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')) @@ q.tsq

              UNION

              SELECT i.sheet_id AS sheet_id
              FROM revision.revision_sheet_items i
              JOIN revision.revision_sheets s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE q.tsq IS NOT NULL
                AND to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
            ),

            base_all AS (
              SELECT s.*
              FROM revision.revision_sheets s
              JOIN (SELECT DISTINCT sheet_id FROM matched_sheet_ids) m
                ON m.sheet_id = s.id
              WHERE 1=1
              {w_all}
            ),

            base_no_status AS (
              SELECT s.*
              FROM revision.revision_sheets s
              JOIN (SELECT DISTINCT sheet_id FROM matched_sheet_ids) m
                ON m.sheet_id = s.id
              WHERE 1=1
              {w_no_status}
            ),

            base_no_target AS (
              SELECT s.*
              FROM revision.revision_sheets s
              JOIN (SELECT DISTINCT sheet_id FROM matched_sheet_ids) m
                ON m.sheet_id = s.id
              WHERE 1=1
              {w_no_target}
            ),

            base_no_tags AS (
              SELECT s.*
              FROM revision.revision_sheets s
              JOIN (SELECT DISTINCT sheet_id FROM matched_sheet_ids) m
                ON m.sheet_id = s.id
              WHERE 1=1
              {w_no_tags}
            ),

            items_matched AS (
              SELECT i.id
              FROM revision.revision_sheet_items i
              JOIN base_all s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE q.tsq IS NULL
                 OR to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
            ),

            counts_status AS (
              SELECT s.status AS key, COUNT(*)::int AS count
              FROM base_no_status s
              GROUP BY s.status
              ORDER BY COUNT(*) DESC, s.status ASC
            ),

            counts_target AS (
              SELECT COALESCE(s.target_type,'') AS key, COUNT(*)::int AS count
              FROM base_no_target s
              GROUP BY COALESCE(s.target_type,'')
              ORDER BY COUNT(*) DESC, key ASC
            ),

            tags_agg AS (
              SELECT t.tag AS key, COUNT(*)::int AS count
              FROM (
                SELECT UNNEST(COALESCE(s.tags, ARRAY[]::text[])) AS tag
                FROM base_no_tags s
              ) t
              WHERE t.tag IS NOT NULL AND t.tag <> ''
              GROUP BY t.tag
              ORDER BY COUNT(*) DESC, t.tag ASC
              LIMIT %s
            )

            SELECT
              (SELECT COUNT(*)::int FROM base_all) AS total_sheets,
              (SELECT COUNT(*)::int FROM items_matched) AS total_items,
              COALESCE((SELECT json_agg(row_to_json(counts_status)) FROM counts_status), '[]'::json) AS counts_by_status,
              COALESCE((SELECT json_agg(row_to_json(counts_target)) FROM counts_target), '[]'::json) AS counts_by_target_type,
              COALESCE((SELECT json_agg(row_to_json(tags_agg)) FROM tags_agg), '[]'::json) AS top_tags
            """,
            tuple([q, q] + p_all + p_no_status + p_no_target + p_no_tags + [top_tags_limit]),
        )

        row = cur.fetchone()
        if isinstance(row, dict):
            return row

        return {
            "total_sheets": int(row[0] or 0),
            "total_items": int(row[1] or 0),
            "counts_by_status": row[2] or [],
            "counts_by_target_type": row[3] or [],
            "top_tags": row[4] or [],
        }
    
    @staticmethod
    def search_revision_grouped(
        cur,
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
    ) -> Tuple[int, List[Dict[str, Any]]]:
        q = (q or "").strip()
        if not q:
            return 0, []

        tags_norm: List[str] = []
        if tags:
            seen = set()
            for t in tags:
                if t is None:
                    continue
                s = str(t).strip().lower()
                if not s or s in seen:
                    continue
                seen.add(s)
                tags_norm.append(s)

        limit = max(1, min(int(limit), 100))
        offset = max(0, int(offset))
        per_sheet_limit = max(0, min(int(per_sheet_limit), 10))

        sort = (sort or "rank").strip().lower()
        order = (order or "desc").strip().lower()
        if order not in ("asc", "desc"):
            order = "desc"

        if sort == "updated_at":
            nulls = "NULLS LAST" if order == "desc" else "NULLS FIRST"
            order_by_sql = f"updated_at {order} {nulls}, sheet_rank DESC, sheet_id DESC"
        elif sort == "title":
            order_by_sql = f"title {order}, sheet_rank DESC, updated_at DESC NULLS LAST, sheet_id DESC"
        else:
            sort = "rank"
            order = "desc"
            order_by_sql = "sheet_rank DESC, updated_at DESC NULLS LAST, sheet_id DESC"

        where_sheet: List[str] = []
        params_sheet: List[Any] = []
        if status is not None:
            where_sheet.append("s.status=%s")
            params_sheet.append(status)
        if target_type is not None:
            where_sheet.append("s.target_type=%s")
            params_sheet.append(target_type)
        if target_id is not None:
            where_sheet.append("s.target_id=%s")
            params_sheet.append(int(target_id))
        if tags_norm:
            where_sheet.append("s.tags @> %s")
            params_sheet.append(tags_norm)

        w_sheet_sql = (" AND " + " AND ".join(where_sheet)) if where_sheet else ""

        headline_opts = (
            "StartSel=<mark>, StopSel=</mark>, MaxFragments=2, "
            "FragmentDelimiter= … , MaxWords=18, MinWords=8"
        )

        fav_only_page_sql = "WHERE is_favorite = true" if favorite_only else ""

        cur.execute(
            f"""
            WITH
            q AS (SELECT plainto_tsquery('french', %s) AS tsq),

            matched_sheets AS (
              SELECT s.id AS sheet_id
              FROM revision.revision_sheets s, q
              WHERE to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')) @@ q.tsq
              UNION
              SELECT i.sheet_id AS sheet_id
              FROM revision.revision_sheet_items i
              JOIN revision.revision_sheets s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
            ),

            base_sheets AS (
              SELECT s.*
              FROM revision.revision_sheets s
              JOIN (SELECT DISTINCT sheet_id FROM matched_sheets) m
                ON m.sheet_id = s.id
              WHERE 1=1
              {w_sheet_sql}
            ),

            sheet_score AS (
              SELECT
                s.id AS sheet_id,
                s.title,
                s.updated_at,
                COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                ts_rank_cd(
                  to_tsvector('french', COALESCE(s.title,'') || ' ' || COALESCE(s.content_md,'')),
                  q.tsq
                ) AS sheet_rank_direct,
                ts_headline('french', COALESCE(s.content_md,''), q.tsq, %s) AS sheet_snippet
              FROM base_sheets s, q
            ),

            item_score AS (
              SELECT
                i.sheet_id,
                i.id AS item_id,
                COALESCE(i.title, '') AS item_title,
                ts_rank_cd(
                  to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')),
                  q.tsq
                ) AS item_rank,
                ts_headline('french', COALESCE(i.body_md,''), q.tsq, %s) AS item_snippet
              FROM revision.revision_sheet_items i
              JOIN base_sheets s ON s.id=i.sheet_id
              CROSS JOIN q
              WHERE to_tsvector('french', COALESCE(i.title,'') || ' ' || COALESCE(i.body_md,'')) @@ q.tsq
            ),

            best_item_rank AS (
              SELECT sheet_id, COALESCE(MAX(item_rank), 0) AS best_item_rank
              FROM item_score
              GROUP BY sheet_id
            ),

            scored_sheets AS (
              SELECT
                ss.sheet_id,
                ss.title,
                ss.updated_at,
                ss.tags,
                ss.sheet_snippet,
                GREATEST(COALESCE(ss.sheet_rank_direct, 0), COALESCE(b.best_item_rank, 0)) AS sheet_rank,
                COALESCE(f.sheet_id IS NOT NULL, false) AS is_favorite
              FROM sheet_score ss
              LEFT JOIN best_item_rank b ON b.sheet_id = ss.sheet_id
              LEFT JOIN revision.user_favorites f
                ON f.sheet_id = ss.sheet_id AND f.user_id = %s
            ),

            total AS (
              SELECT COUNT(*)::int AS total_sheets
              FROM scored_sheets
              {("WHERE is_favorite = true" if favorite_only else "")}
            ),

            page AS (
              SELECT *
              FROM scored_sheets
              {fav_only_page_sql}
              ORDER BY {order_by_sql}
              LIMIT %s OFFSET %s
            ),

            ranked_items AS (
              SELECT
                i.sheet_id,
                i.item_id,
                i.item_title,
                i.item_rank,
                i.item_snippet,
                ROW_NUMBER() OVER (PARTITION BY i.sheet_id ORDER BY i.item_rank DESC, i.item_id DESC) AS rn
              FROM item_score i
              JOIN page p ON p.sheet_id = i.sheet_id
            )

            SELECT
              (SELECT total_sheets FROM total) AS total_sheets,
              p.sheet_id,
              p.title,
              p.updated_at,
              p.tags,
              p.sheet_rank,
              p.sheet_snippet,
              p.is_favorite,
              ri.item_id,
              ri.item_title,
              ri.item_rank,
              ri.item_snippet
            FROM page p
            LEFT JOIN ranked_items ri
              ON ri.sheet_id = p.sheet_id
             AND ri.rn <= %s
            ORDER BY {order_by_sql}, ri.rn ASC NULLS LAST
            """,
            tuple([q, headline_opts, headline_opts, user_id] + params_sheet + [limit, offset, per_sheet_limit]),
        )

        rows = _fetchall_dict(cur)
        if not rows:
            return 0, []

        total_sheets = int(rows[0].get("total_sheets") or 0)

        grouped: Dict[int, Dict[str, Any]] = {}
        order_list: List[int] = []

        for r in rows:
            sid = int(r["sheet_id"])
            if sid not in grouped:
                grouped[sid] = {
                    "sheet_id": sid,
                    "title": r.get("title") or "",
                    "updated_at": r.get("updated_at"),
                    "tags": list(r.get("tags") or []),
                    "rank": float(r.get("sheet_rank") or 0.0),
                    "sheet_snippet": (r.get("sheet_snippet") or "").strip(),
                    "is_favorite": bool(r.get("is_favorite") or False),
                    "items": [],
                }
                order_list.append(sid)

            if r.get("item_id") is not None:
                grouped[sid]["items"].append(
                    {
                        "item_id": int(r["item_id"]),
                        "title": (r.get("item_title") or "").strip() or grouped[sid]["title"],
                        "snippet": (r.get("item_snippet") or "").strip(),
                        "rank": float(r.get("item_rank") or 0.0),
                    }
                )

        for sid in order_list:
            if not grouped[sid]["sheet_snippet"]:
                grouped[sid]["sheet_snippet"] = grouped[sid]["title"]
            for it in grouped[sid]["items"]:
                if not it["snippet"]:
                    it["snippet"] = it["title"]

        return total_sheets, [grouped[sid] for sid in order_list]
    
  