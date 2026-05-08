from __future__ import annotations
import hashlib
from typing import Any, Dict, List, Optional
import psycopg2
from psycopg2.extras import Json



class DigitizationRepo:


    @staticmethod
    def upsert_source_page(
        cur,
        *,
        source_id: int, 
        page_no: int,
        text: Optional[str],
        ocr_text: Optional[str] = None,
        word_count: Optional[int] = None,
        is_title_page: bool = False,
        layout_type: Optional[str] = "unknown",
        aspect_ratio: Optional[float] = None,
    ) -> int:
        cur.execute("""
            source_id, page_no, text, ocr_text,
            word_count, is_title_page, layout_type, aspect_ratio
        )
        VALUES (%s, %s, %s, %s,%s, %s, %s,%s) 
            ON CONFILCT (source_pages, page_no) DO UPDATE
                    SET
                    text  = EXCLUDED.text,
                    ocr_text = EXCLUDED.ocr_text,
                    word_count = EXCLUDED.word_count,
                    is_title_page = EXCLUDED.is_title_page,
                    layout_type = EXCLUDED.layout_type,
                    aspect_ratio = EXCLUDED.aspect_ratio
            RETURNING id
        """,(source_id, page_no, text, ocr_text,
                word_count, is_title_page, layout_type, aspect_ratio
                
            ))
        return cur.fetchone()[0]
    
    @staticmethod
    def list_source_pages_enriched(
        cur, 
        source_id: int
    ) -> List[Dict[str, Any]]:
        cur.execute("""
        SELECT id, source_id, page_no, text, ocr_text,
                    word_count, is_title_page, layout_type, 
                    aspect_ratio, created_at
            FROM academics.source_pages
                    WHERE source_id = %s
                ORDER BY page_no ASC
        """,(source_id))

        cols = ["id", "source_id","page_no", "text", "ocr_text",
                "word_count", "is_title_page", "layout_type", "aspect_ratio", "created_at"]
        
        return [dict(zip(cols, row)) for row in cur.fetchall()]

    @staticmethod
    def insert_heading(
        cur, 
        *,
        source_id: int,
        page_no: int,
        heading_text: str,
        heading_level: int,
        confidence: Optional[float],
    ) -> Optional[int]:
        cur.execute("""
            INSERT INTO academics.detected_headings(
                    source_id, page_no, heading_text, heading_level, confidence
                    )
                VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (source_id, page_no, heading_text) DO NOTHING
                    RETURNING id
        """,(source_id, page_no, heading_text, heading_level, confidence))
        row = cur.fetchone()
        return int(row[0]) if row else None
    
    @staticmethod
    def bulk_insert_heading(
        cur,
        *,
        source_id: int, 
        headings: List[Dict[str, Any]]
    ) -> int:
        
        inserted = 0
        for h in headings:
            hid = DigitizationRepo.insert_heading(
                cur, 
                source_id=source_id,
                page_no=h["page_no"],
                heading_text=h["heading_text"],
                heading_level=h.get("heading_level", 1),
                confidence=h.get("confidence")
            )
            if hid:
                inserted += 1
        return inserted
    
    @staticmethod
    def list_headings(
        cur, 
        source_id: int, 
        *,
        validated_only: bool = False,
    ) -> List[Dict[str, Any]]:
        query="""
        SELECT id, source_id, page_no, heading_text,
        heading_level, confidence, is_validated, created_at
        FROM academics.detected_headings
        WHERE source_id = %s
        """

        params: List[Any] = [source_id]
        if validated_only:
            query += "AND is_validated = TRUE"
        query += "ORDER BY page_no ASC, heading_level ASC"

        cur.execute(query, params)
        cols = ["id","source_id","page_no","heading_text",
                "heading_level","confidence","is_validated","created_at"]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    
    @staticmethod
    def validate_headings(
        cur, 
        *,
        heading_ids: List[int],
        is_validated: bool = True
    ) -> int:
        cur.execute("""
        UPDATE academics.detected_headings
                    SET is_validated = %s
                WHERE id = ANY(%s)
        """,(is_validated, heading_ids))
        return cur.rowcount()
    
    @staticmethod
    def delete_headings_for_source(cur, source_id: int) -> int:
        cur.execute("DELETE FROM academics.detected_headings WHERE source_id = %s RETURNING id",
                    (source_id,))
        return len(cur.fetchall())
    
    @staticmethod
    def create_section_with_trace(
        cur,
        *,
        course_id: int,
        version_id: int,
        parent_id: Optional[int],
        position: int,
        title: str,
        content_md: Optional[str],
        section_type: str,
        generation_mode: str,
        source_page_start: Optional[int],
        source_page_end: Optional[int],
        pedagogical_objectives: Optional[str] = None,
        estimated_minutes: Optional[int] = None,
        difficulty: Optional[int] = None,
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.sections (
                course_id, version_id, parent_id, position,
                title, content_md, section_type,
                generation_mode, source_page_start, source_page_end,
                pedagogical_objectives, estimated_minutes, difficulty
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                course_id, version_id, parent_id, position,
                title, content_md, section_type,
                generation_mode, source_page_start, source_page_end,
                pedagogical_objectives, estimated_minutes, difficulty,
            ),
        )
        return cur.fetchone()[0]
 
    @staticmethod
    def bulk_create_sections(
        cur,
        *,
        course_id: int,
        version_id: int,
        sections: List[Dict[str, Any]],
    ) -> List[int]:
        """
        Insertion en masse des sections générées.
        sections = liste de dicts avec les champs de create_section_with_trace.
        """
        ids: List[int] = []
        for sec in sections:
            sid = DigitizationRepo.create_section_with_trace(
                cur,
                course_id=course_id,
                version_id=version_id,
                parent_id=sec.get("parent_id"),
                position=sec["position"],
                title=sec["title"],
                content_md=sec.get("content_md"),
                section_type=sec.get("section_type", "CHAPTER"),
                generation_mode=sec.get("generation_mode", "AUTO_CHAPTER"),
                source_page_start=sec.get("source_page_start"),
                source_page_end=sec.get("source_page_end"),
                pedagogical_objectives=sec.get("pedagogical_objectives"),
                estimated_minutes=sec.get("estimated_minutes"),
                difficulty=sec.get("difficulty"),
            )
            ids.append(sid)
        return ids
 
    @staticmethod
    def delete_generated_sections(
        cur,
        *,
        course_id: int,
        version_id: int,
    ) -> int:
        """Supprime toutes les sections auto-générées (non MANUAL) d'une version."""
        cur.execute(
            """
            DELETE FROM academics.sections
            WHERE course_id = %s
              AND version_id = %s
              AND generation_mode <> 'MANUAL'
            RETURNING id
            """,
            (course_id, version_id),
        )
        return len(cur.fetchall())
 
    @staticmethod
    def list_sections_with_trace(
        cur,
        *,
        course_id: int,
        version_id: int,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                s.id, s.course_id, s.version_id, s.parent_id,
                s.position, s.title, s.content_md, s.section_type,
                s.generation_mode, s.source_page_start, s.source_page_end,
                s.pedagogical_objectives, s.estimated_minutes, s.difficulty,
                s.created_at, s.updated_at
            FROM academics.sections s
            WHERE s.course_id = %s AND s.version_id = %s
            ORDER BY s.position ASC, s.id ASC
            """,
            (course_id, version_id),
        )
        cols = [
            "id","course_id","version_id","parent_id","position",
            "title","content_md","section_type","generation_mode",
            "source_page_start","source_page_end",
            "pedagogical_objectives","estimated_minutes","difficulty",
            "created_at","updated_at",
        ]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    
    @staticmethod
    def upsert_page_media_asset(
        cur,
        *,
        source_id: int,
        page_no: int,
        kind: str,
        mime_type: str,
        data: bytes,
        checksum_md5: str,
        bbox: Optional[Dict[str, Any]] = None,
        width_px: Optional[int] = None,
        height_px: Optional[int] = None,
        caption: Optional[str] = None,
        attachment_status: str = "PENDING",
    ) -> Optional[int]:
        cur.execute(
            """
            INSERT INTO academics.page_media_assets (
                source_id, page_no, kind, mime_type,
                data, checksum_md5, bbox, width_px, height_px,
                caption, attachment_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_id, checksum_md5) DO NOTHING
            RETURNING id
            """,
            (
                source_id, page_no, kind, mime_type,
                psycopg2.Binary(data), checksum_md5,
                Json(bbox) if bbox else None,
                width_px, height_px, caption, attachment_status,
            ),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
 
    @staticmethod
    def bulk_upsert_media_assets(
        cur,
        *,
        source_id: int,
        assets: List[Dict[str, Any]],
    ) -> int:
        """Retourne le nombre d'assets réellement insérés (sans doublons MD5)."""
        inserted = 0
        for asset in assets:
            asset_id = DigitizationRepo.upsert_page_media_asset(
                cur,
                source_id=source_id,
                page_no=asset["page_no"],
                kind=asset.get("kind", "figure"),
                mime_type=asset["mime_type"],
                data=asset["data"],
                checksum_md5=asset["checksum_md5"],
                bbox=asset.get("bbox"),
                width_px=asset.get("width_px"),
                height_px=asset.get("height_px"),
                caption=asset.get("caption"),
            )
            if asset_id:
                inserted += 1
        return inserted
 
    @staticmethod
    def assign_media_to_sections(
        cur,
        *,
        source_id: int,
        section_page_map: Dict[int, int],
    ) -> int:
        """
        Assigne automatiquement les médias aux sections par correspondance de pages.
        section_page_map = {page_no: section_id}
        """
        updated = 0
        for page_no, section_id in section_page_map.items():
            cur.execute(
                """
                UPDATE academics.page_media_assets
                SET
                    attached_section_id = %s,
                    attachment_status   = 'AUTO'
                WHERE source_id = %s
                  AND page_no = %s
                  AND attachment_status = 'PENDING'
                """,
                (section_id, source_id, page_no),
            )
            updated += cur.rowcount
        return updated
 
    @staticmethod
    def assign_media_asset_manual(
        cur,
        *,
        media_asset_id: int,
        section_id: Optional[int],
        status: str,
    ) -> bool:
        cur.execute(
            """
            UPDATE academics.page_media_assets
            SET
                attached_section_id = %s,
                attachment_status   = %s
            WHERE id = %s
            RETURNING id
            """,
            (section_id, status, media_asset_id),
        )
        return cur.fetchone() is not None
 
    @staticmethod
    def list_media_assets(
        cur,
        source_id: int,
        *,
        status_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT
                id, source_id, page_no, kind, mime_type,
                storage_key, checksum_md5, bbox,
                width_px, height_px, caption,
                attached_section_id, attachment_status, created_at
            FROM academics.page_media_assets
            WHERE source_id = %s
        """
        params: List[Any] = [source_id]
        if status_filter:
            query += " AND attachment_status = %s"
            params.append(status_filter)
        query += " ORDER BY page_no ASC, id ASC"
 
        cur.execute(query, params)
        cols = [
            "id","source_id","page_no","kind","mime_type",
            "storage_key","checksum_md5","bbox",
            "width_px","height_px","caption",
            "attached_section_id","attachment_status","created_at",
        ]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
 
    @staticmethod
    def count_media_by_status(cur, source_id: int) -> Dict[str, int]:
        cur.execute(
            """
            SELECT attachment_status, COUNT(*)
            FROM academics.page_media_assets
            WHERE source_id = %s
            GROUP BY attachment_status
            """,
            (source_id,),
        )
        return {row[0]: row[1] for row in cur.fetchall()}
    
    @staticmethod
    def create_job(
        cur, 
        *, 
        source_id: int, 
        course_id: Optional[int] = None
    ) -> int: 
        cur.execute("""
        INSERT INTO academics.digitization_jobs (
                    source_id, course_id, status
                    )
            VALUES (%s, %s, 'QUEUED')
                    RETURNING id
        """,(source_id, course_id))

        return cur.fetchone()[0]
    
    @staticmethod
    def update_job_status(
      cur,
        *,
        job_id: int,
        status: str,
        step_results: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        error_step: Optional[str] = None,
        mark_started: bool = False,
        mark_done: bool = False,
    ) -> None:
        updates = ["status = %s"]
        params: List[Any] = [status]
 
        if step_results is not None:
            # Merge avec les résultats existants (jsonb ||)
            updates.append("step_results = step_results || %s::jsonb")
            params.append(Json(step_results))
 
        if error_message is not None:
            updates.append("error_message = %s")
            params.append(error_message)
 
        if error_step is not None:
            updates.append("error_step = %s")
            params.append(error_step)
 
        if mark_started:
            updates.append("started_at = NOW()")
 
        if mark_done:
            updates.append("done_at = NOW()")
 
        params.append(job_id)
        cur.execute(
            f"UPDATE academics.digitization_jobs SET {', '.join(updates)} WHERE id = %s",
            params,
        )
 
    @staticmethod
    def get_job_by_id(cur, job_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id, source_id, course_id, status,
                step_results, error_message, error_step,
                started_at, done_at, created_at, updated_at
            FROM academics.digitization_jobs
            WHERE id = %s
            LIMIT 1
            """,
            (job_id,),
        )
        row = cur.fetchone()
        if not row:
            return None
        cols = [
            "id","source_id","course_id","status",
            "step_results","error_message","error_step",
            "started_at","done_at","created_at","updated_at",
        ]
        return dict(zip(cols, row))
 
    @staticmethod
    def get_latest_job_for_source(
        cur,
        source_id: int,
    ) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id, source_id, course_id, status,
                step_results, error_message, error_step,
                started_at, done_at, created_at, updated_at
            FROM academics.digitization_jobs
            WHERE source_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (source_id,),
        )
        row = cur.fetchone()
        if not row:
            return None
        cols = [
            "id","source_id","course_id","status",
            "step_results","error_message","error_step",
            "started_at","done_at","created_at","updated_at",
        ]
        return dict(zip(cols, row))
 
    @staticmethod
    def list_jobs_for_source(
        cur,
        source_id: int,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id, source_id, course_id, status,
                step_results, error_message, error_step,
                started_at, done_at, created_at, updated_at
            FROM academics.digitization_jobs
            WHERE source_id = %s
            ORDER BY created_at DESC
            """,
            (source_id,),
        )
        cols = [
            "id","source_id","course_id","status",
            "step_results","error_message","error_step",
            "started_at","done_at","created_at","updated_at",
        ]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    
    @staticmethod
    def update_source_document_metadata(
        cur,
        *,
        source_id: int,
        author: Optional[str] = None,
        institution: Optional[str] = None,
        academic_year: Optional[str] = None,
        page_count: Optional[int] = None,
        doc_mode: Optional[str] = None,
        checksum_md5: Optional[str] = None,
    ) -> None:
        updates: List[str] = []
        params: List[Any] = []
 
        if author is not None:
            updates.append("author = %s")
            params.append(author)
        if institution is not None:
            updates.append("institution = %s")
            params.append(institution)
        if academic_year is not None:
            updates.append("academic_year = %s")
            params.append(academic_year)
        if page_count is not None:
            updates.append("page_count = %s")
            params.append(page_count)
        if doc_mode is not None:
            updates.append("doc_mode = %s")
            params.append(doc_mode)
        if checksum_md5 is not None:
            updates.append("checksum_md5 = %s")
            params.append(checksum_md5)
 
        if not updates:
            return
 
        params.append(source_id)
        cur.execute(
            f"UPDATE academics.sources SET {', '.join(updates)} WHERE id = %s",
            params,
        )

    @staticmethod
    def get_media_for_section(
        cur,
        section_id: int,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id, source_id, page_no, kind, mime_type,
                checksum_md5, width_px, height_px,
                caption, attachment_status
            FROM academics.page_media_assets
            WHERE attached_section_id = %s
              AND attachment_status IN ('AUTO', 'CONFIRMED')
            ORDER BY page_no ASC, id ASC
            """,
            (section_id,),
        )
        cols = [
            "id","source_id","page_no","kind","mime_type",
            "checksum_md5","width_px","height_px",
            "caption","attachment_status",
        ]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
 
    @staticmethod
    def get_source_file_bytes(cur, source_id: int) -> Optional[bytes]:
        """Récupère les bytes du PDF stocké en DB."""
        cur.execute(
            """
            SELECT pdf_data
            FROM academics.source_files
            WHERE source_id = %s
            LIMIT 1
            """,
            (source_id,),
        )
        row = cur.fetchone()
        if not row or row[0] is None:
            return None
        return bytes(row[0])