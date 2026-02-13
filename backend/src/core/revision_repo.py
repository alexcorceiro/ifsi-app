from __future__ import annotations
from typing import Any, Dict, List, Optional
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
    def get_sheet(cur, sheet_id: int):
        cur.execute(
            "SELECT * FROM revision.revision_sheets WHERE id=%s",
            (sheet_id,),
        )
        return _fetchone_dict(cur)
    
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