from __future__ import annotations
from typing import Any, Dict , List, Optional, Sequence
from psycopg2.extras import Json
import hashlib
import psycopg2
import fitz
from utils.file_storage import build_public_asset_url

class CourseRepo:

    @staticmethod
    def _validate_pdf_bytes(pdf_bytes: bytes) -> int:
        if not isinstance(pdf_bytes, (bytes, bytearray)):
            raise ValueError("Le contenu PDF n'est pas un flux binaire valide.")

        pdf_bytes = bytes(pdf_bytes)

        if not pdf_bytes:
            raise ValueError("Le PDF est vide.")

        if len(pdf_bytes) < 32:
            raise ValueError("Le PDF est trop petit pour etre valide.")

        if not pdf_bytes.startswith(b"%PDF-"):
            raise ValueError("Signature PDF invalide.")

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Impossible d'ouvrir le PDF: {str(exc)}")

        try:
            page_count = doc.page_count
        finally:
            doc.close()

        if page_count <= 0:
            raise ValueError("Le PDF ne contient aucune page.")

        return page_count


    def get_ue_by_code(cur, ue_code: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, code, title, year_no, semester_no, ects
            FROM academics.ue
            WHERE code = %s
            LIMIT 1
            """,
            (ue_code,),
        )

        row = cur.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "code": row[1],
            "title": row[2],
            "year_no": row[3],
            "semester_no": row[4],
            "ects": row[5],
        }
    
    @staticmethod
    def create_media_asset(
        cur,
        *,
        kind: str,
        storage_key: str,
        original_name: Optional[str],
        mime_type: str,
        file_size: Optional[int],
        width_px: Optional[int],
        height_px: Optional[int],
        checksum_md5: Optional[str],
        alt_text: Optional[str],
        created_by: Optional[int],
    ) -> int:
        cur.execute(
            """
            INSERT INTO media.assets (
                kind,
                storage_key,
                original_name,
                mime_type,
                file_size,
                width_px,
                height_px,
                checksum_md5,
                alt_text,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                kind,
                storage_key,
                original_name,
                mime_type,
                file_size,
                width_px,
                height_px,
                checksum_md5,
                alt_text,
                created_by,
            ),
        )
        return cur.fetchone()[0]

    
    @staticmethod
    def create_course(
        cur,
        *,
        ue_id: int,
        code: str,
        slug: Optional[str],
        title: str,
        description: Optional[str],
        description_short: Optional[str],
        semester_no: Optional[int],
        year_no: Optional[int],
        ects: Optional[float],
        order_no: int,
        doc_mode: str,
        status: str,
        is_active: bool,
        cover_asset_id: Optional[int],
        created_by: Optional[int],
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.courses (
                ue_id,
                code,
                slug,
                title,
                description,
                description_short,
                semester_no,
                year_no,
                ects,
                order_no,
                doc_mode,
                status,
                is_active,
                cover_asset_id,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                ue_id,
                code,
                slug,
                title,
                description,
                description_short,
                semester_no,
                year_no,
                ects,
                order_no,
                doc_mode,
                status,
                is_active,
                cover_asset_id,
                created_by,
            ),
        )
        return cur.fetchone()[0]
    
    @staticmethod
    def create_source(
        cur,
        *,
        source_type: str,
        title: str,
        original_filename: Optional[str],
        storage_key: Optional[str],
        external_url: Optional[str],
        mime_type: str,
        file_size: Optional[int],
        page_count: Optional[int],
        language: Optional[str],
        year: Optional[int],
        doc_mode: str,
        checksum_md5: Optional[str],
        created_by: Optional[int],
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.sources (
                source_type,
                title,
                original_filename,
                storage_key,
                external_url,
                mime_type,
                file_size,
                page_count,
                language,
                year,
                doc_mode,
                checksum_md5,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                source_type,
                title,
                original_filename,
                storage_key,
                external_url,
                mime_type,
                file_size,
                page_count,
                language,
                year,
                doc_mode,
                checksum_md5,
                created_by,
            ),
        )
        return cur.fetchone()[0]

    @staticmethod
    def insert_source_file(
        cur,
        *,
        source_id: int,
        pdf_data: bytes,
        storage_mode: str = "DB",
    ) -> int:
        if not isinstance(pdf_data, (bytes, bytearray)):
            raise TypeError(f"pdf_data doit etre de type bytes, recu={type(pdf_data).__name__}")

        pdf_data = bytes(pdf_data)

        if not pdf_data:
            raise ValueError("pdf_data est vide.")

        cur.execute(
            """
            INSERT INTO academics.source_files (
                source_id,
                pdf_data,
                storage_mode
            )
            VALUES (%s, %s, %s)
            ON CONFLICT (source_id)
            DO UPDATE SET
                pdf_data = EXCLUDED.pdf_data,
                storage_mode = EXCLUDED.storage_mode
            RETURNING id
            """,
            (
                source_id,
                psycopg2.Binary(pdf_data),
                storage_mode,
            ),
        )
        return cur.fetchone()[0]

    @staticmethod
    def create_course_version(
        cur,
        *,
        course_id: int,
        version_no: int,
        version_label: str,
        status: str,
        changelog: Optional[str],
        published_at,
        created_by: Optional[int],
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.course_versions (
                course_id,
                version_no,
                version_label,
                status,
                changelog,
                published_at,
                created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                course_id,
                version_no,
                version_label,
                status,
                changelog,
                published_at,
                created_by,
            ),
        )
        return cur.fetchone()[0]
    
    @staticmethod
    def set_published_version(
        cur,
        *,
        course_id: int,
        version_id: int,
    ) -> None:
        cur.execute(
            """
            UPDATE academics.courses
            SET published_version_id = %s
            WHERE id = %s
            """,
            (version_id, course_id),
        )

    @staticmethod
    def create_course_source_link(
        cur,
        *,
        course_id: int,
        version_id: Optional[int],
        source_id: int,
        role: str,
        doc_mode: str,
        images_policy: str,
        language: Optional[str],
        is_primary: bool,
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.course_sources (
                course_id,
                version_id,
                source_id,
                role,
                doc_mode,
                images_policy,
                language,
                is_primary
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                course_id,
                version_id,
                source_id,
                role,
                doc_mode,
                images_policy,
                language,
                is_primary,
            ),
        )
        return cur.fetchone()[0]

    @staticmethod
    def get_course_tag_by_label(cur, label: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, label, slug
            FROM academics.course_tags
            WHERE lower(label) = lower(%s)
            LIMIT 1
            """,
            (label,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "label": row[1],
            "slug": row[2],
        }

    @staticmethod
    def create_course_tag(
        cur,
        *,
        label: str,
        slug: Optional[str],
        description: Optional[str] = None,
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.course_tags (
                label,
                slug,
                description
            )
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (label, slug, description),
        )
        return cur.fetchone()[0]

    @staticmethod
    def attach_course_tag(
        cur,
        *,
        course_id: int,
        tag_id: int,
    ) -> None:
        cur.execute(
            """
            INSERT INTO academics.course_tag_links (
                course_id,
                tag_id
            )
            VALUES (%s, %s)
            ON CONFLICT (course_id, tag_id) DO NOTHING
            """,
            (course_id, tag_id),
        )

    @staticmethod
    def attach_course_tags_bulk(
        cur,
        *,
        course_id: int,
        tag_ids: Sequence[int],
    ) -> None:
        for tag_id in tag_ids:
            CourseRepo.attach_course_tag(cur, course_id=course_id, tag_id=tag_id)

    @staticmethod
    def get_course_by_id(cur, course_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                c.id,
                c.ue_id,
                ue.code AS ue_code,
                ue.title AS ue_title,
                c.code,
                c.slug,
                c.title,
                c.description,
                c.description_short,
                c.semester_no,
                c.year_no,
                c.ects,
                c.order_no,
                c.doc_mode,
                c.status,
                c.is_active,
                c.cover_asset_id,
                ma.storage_key AS cover_url,
                c.created_by,
                c.published_version_id,
                c.created_at,
                c.updated_at
            FROM academics.courses c
            JOIN academics.ue ue ON ue.id = c.ue_id
            LEFT JOIN media.assets ma ON ma.id = c.cover_asset_id
            WHERE c.id = %s
            LIMIT 1
            """,
            (course_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "ue_id": row[1],
            "ue_code": row[2],
            "ue_title": row[3],
            "code": row[4],
            "slug": row[5],
            "title": row[6],
            "description": row[7],
            "description_short": row[8],
            "semester_no": row[9],
            "year_no": row[10],
            "ects": row[11],
            "order_no": row[12],
            "doc_mode": row[13],
            "status": row[14],
            "is_active": row[15],
            "cover_asset_id": row[16],
            "cover_url": build_public_asset_url(row[17]),
            "created_by": row[18],
            "published_version_id": row[19],
            "created_at": row[20],
            "updated_at": row[21],
        }

    @staticmethod
    def get_course_tags(cur, course_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT t.id, t.label, t.slug
            FROM academics.course_tag_links ctl
            JOIN academics.course_tags t ON t.id = ctl.tag_id
            WHERE ctl.course_id = %s
            ORDER BY t.label ASC
            """,
            (course_id,),
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "label": row[1],
                "slug": row[2],
            }
            for row in rows
        ]

    @staticmethod
    def get_course_versions(cur, course_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                version_no,
                version_label,
                status,
                published_at,
                created_at,
                updated_at
            FROM academics.course_versions
            WHERE course_id = %s
            ORDER BY version_no DESC
            """,
            (course_id,),
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "version_no": row[1],
                "version_label": row[2],
                "status": row[3],
                "published_at": row[4],
                "created_at": row[5],
                "updated_at": row[6],
            }
            for row in rows
        ]

    @staticmethod
    def get_course_sources(cur, course_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                s.id,
                s.title,
                s.source_type,
                cs.role,
                cs.doc_mode,
                s.mime_type,
                s.storage_key,
                s.external_url,
                s.page_count,
                s.checksum_md5,
                s.created_at
            FROM academics.course_sources cs
            JOIN academics.sources s ON s.id = cs.source_id
            WHERE cs.course_id = %s
            ORDER BY s.created_at DESC
            """,
            (course_id,),
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "title": row[1],
                "source_type": row[2],
                "role": row[3],
                "doc_mode": row[4],
                "mime_type": row[5],
                "storage_key": row[6],
                "external_url": row[7],
                "page_count": row[8],
                "checksum_md5": row[9],
                "created_at": row[10],
            }
            for row in rows
        ]
    
    @staticmethod
    def find_course_by_slug(cur, slug: str) -> Optional[Dict[str, Any]]:
        cur.execute("""
        SELECT c.id, c.ue_id, c.code, c.slug, c.title, c.status, c.is_active, c.created_at, c.updated_at
                    FROM academics.courses c
                    WHERE c.slug = %s
                    LIMIT 1
        """,(slug,),)
        row = cur.fetchone()
        if not row:
            return None
        
        return {
            "id": row[0],
            "ue_id": row[1],
            "code": row[2],
            "slug": row[3],
            "title": row[4],
            "status": row[5],
            "is_active": row[6],
            "created_at": row[7],
            "updated_at": row[8],
        }
    
    @staticmethod
    def find_course_by_code_and_ue(cur, ue_id: int, code: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                c.id,
                c.ue_id,
                c.code,
                c.slug,
                c.title,
                c.status,
                c.is_active,
                c.created_at,
                c.updated_at
            FROM academics.courses c
            WHERE c.ue_id = %s
              AND c.code = %s
            LIMIT 1
            """,
            (ue_id, code),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "ue_id": row[1],
            "code": row[2],
            "slug": row[3],
            "title": row[4],
            "status": row[5],
            "is_active": row[6],
            "created_at": row[7],
            "updated_at": row[8],
        }

    @staticmethod
    def get_course_sections(
    cur,
    course_id: int,
    version_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
        if version_id is not None:
            cur.execute(
                """
                SELECT
                    id,
                    parent_id,
                    position,
                    title,
                    content_md,
                    section_type,
                    pedagogical_objectives,
                    estimated_minutes,
                    difficulty,
                    source_page_start,
                    source_page_end,
                    generation_mode,
                    created_at,
                    updated_at
                FROM academics.sections
                WHERE course_id = %s
                AND version_id = %s
                ORDER BY position ASC, id ASC
                """,
                (course_id, version_id),
            )
        else:
            cur.execute(
                """
                SELECT
                    s.id,
                    s.parent_id,
                    s.position,
                    s.title,
                    s.content_md,
                    s.section_type,
                    s.pedagogical_objectives,
                    s.estimated_minutes,
                    s.difficulty,
                    s.source_page_start,
                    s.source_page_end,
                    s.generation_mode,
                    s.created_at,
                    s.updated_at
                FROM academics.sections s
                JOIN academics.courses c ON c.id = s.course_id
                WHERE s.course_id = %s
                AND (
                    c.published_version_id IS NULL
                    OR s.version_id = c.published_version_id
                )
                ORDER BY s.position ASC, s.id ASC
                """,
                (course_id,),
            )

        rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "parent_id": row[1],
                "position": row[2],
                "title": row[3],
                "content_md": row[4],
                "section_type": row[5],
                "pedagogical_objectives": row[6],
                "estimated_minutes": row[7],
                "difficulty": row[8],
                "source_page_start": row[9],
                "source_page_end": row[10],
                "generation_mode": row[11],
                "created_at": row[12],
                "updated_at": row[13],
            }
            for row in rows
        ]

    @staticmethod
    def create_section(
    cur,
    *,
    course_id: int,
    version_id: int,
    parent_id: Optional[int],
    position: int,
    title: str,
    content_md: Optional[str],
    section_type: str,
    pedagogical_objectives: Optional[str],
    estimated_minutes: Optional[int],
    difficulty: Optional[int],
    source_page_start: Optional[int] = None,
    source_page_end: Optional[int] = None,
    generation_mode: str = "MANUAL",
) -> int:
        cur.execute(
            """
            INSERT INTO academics.sections (
                course_id,
                version_id,
                parent_id,
                position,
                title,
                content_md,
                section_type,
                pedagogical_objectives,
                estimated_minutes,
                difficulty,
                source_page_start,
                source_page_end,
                generation_mode
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (course_id, version_id, position)
            DO UPDATE SET
                title = EXCLUDED.title,
                content_md = EXCLUDED.content_md,
                section_type = EXCLUDED.section_type,
                pedagogical_objectives = EXCLUDED.pedagogical_objectives,
                estimated_minutes = EXCLUDED.estimated_minutes,
                difficulty = EXCLUDED.difficulty,
                source_page_start = EXCLUDED.source_page_start,
                source_page_end = EXCLUDED.source_page_end,
                generation_mode = EXCLUDED.generation_mode,
                updated_at = NOW()
            RETURNING id
            """,
            (
                course_id,
                version_id,
                parent_id,
                position,
                title,
                content_md,
                section_type,
                pedagogical_objectives,
                estimated_minutes,
                difficulty,
                source_page_start,
                source_page_end,
                generation_mode,
            ),
        )

        return cur.fetchone()[0]

    @staticmethod
    def list_courses(
        cur,
        *,
        page: int = 1,
        page_size: int = 20,
        ue_id: Optional[int] = None,
        semester_no: Optional[int] = None,
        year_no: Optional[int] = None,
        status: Optional[str] = None,
        is_active: Optional[bool] = None,
        q: Optional[str] = None,
        tag_ids: Optional[Sequence[int]] = None,
    ) -> Dict[str, Any]:
        where_clauses = []
        params: List[Any] = []

        if ue_id is not None:
            where_clauses.append("c.ue_id = %s")
            params.append(ue_id)

        if semester_no is not None:
            where_clauses.append("c.semester_no = %s")
            params.append(semester_no)

        if year_no is not None:
            where_clauses.append("c.year_no = %s")
            params.append(year_no)

        if status is not None:
            where_clauses.append("c.status = %s")
            params.append(status)

        if is_active is not None:
            where_clauses.append("c.is_active = %s")
            params.append(is_active)

        if q:
            where_clauses.append(
                """
                (
                    c.title ILIKE %s
                    OR c.description ILIKE %s
                    OR c.description_short ILIKE %s
                    OR ue.code ILIKE %s
                    OR ue.title ILIKE %s
                )
                """
            )
            like_q = f"%{q}%"
            params.extend([like_q, like_q, like_q, like_q, like_q])

        if tag_ids:
            where_clauses.append(
                """
                EXISTS (
                    SELECT 1
                    FROM academics.course_tag_links ctl
                    WHERE ctl.course_id = c.id
                      AND ctl.tag_id = ANY(%s)
                )
                """
            )
            params.append(list(tag_ids))

        where_sql = ""
        if where_clauses:
            where_sql = "WHERE " + " AND ".join(where_clauses)

        count_sql = f"""
            SELECT COUNT(*)
            FROM academics.courses c
            JOIN academics.ue ue ON ue.id = c.ue_id
            {where_sql}
        """

        cur.execute(count_sql, params)
        total = cur.fetchone()[0]

        offset = (page - 1) * page_size
        list_params = params + [page_size, offset]

        list_sql = f"""
            SELECT
                c.id,
                c.ue_id,
                ue.code AS ue_code,
                c.code,
                c.slug,
                c.title,
                c.description_short,
                c.semester_no,
                c.year_no,
                c.ects,
                c.order_no,
                c.doc_mode,
                c.status,
                c.is_active,
                c.cover_asset_id,
                ma.storage_key AS cover_url,
                c.created_at,
                c.updated_at
            FROM academics.courses c
            JOIN academics.ue ue ON ue.id = c.ue_id
            LEFT JOIN media.assets ma ON ma.id = c.cover_asset_id
            {where_sql}
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT %s OFFSET %s
        """

        cur.execute(list_sql, list_params)
        rows = cur.fetchall()

        items: List[Dict[str, Any]] = []
        for row in rows:
            course_id = row[0]
            tags = CourseRepo.get_course_tags(cur, course_id)

            items.append(
                {
                    "id": row[0],
                    "ue_id": row[1],
                    "ue_code": row[2],
                    "code": row[3],
                    "slug": row[4],
                    "title": row[5],
                    "description_short": row[6],
                    "semester_no": row[7],
                    "year_no": row[8],
                    "ects": row[9],
                    "order_no": row[10],
                    "doc_mode": row[11],
                    "status": row[12],
                    "is_active": row[13],
                    "cover_asset_id": row[14],
                    "cover_url": row[15],
                    "tags": [tag["label"] for tag in tags],
                    "created_at": row[16],
                    "updated_at": row[17],
                }
            )

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @staticmethod
    def update_course(
        cur,
        *,
        course_id: int,
        ue_id: Optional[int] = None,
        code: Optional[str] = None,
        slug: Optional[str] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        description_short: Optional[str] = None,
        semester_no: Optional[int] = None,
        year_no: Optional[int] = None,
        ects: Optional[float] = None,
        order_no: Optional[int] = None,
        doc_mode: Optional[str] = None,
        status: Optional[str] = None,
        is_active: Optional[bool] = None,
        cover_asset_id: Optional[int] = None,
    ) -> None:
        updates = []
        params: List[Any] = []

        if ue_id is not None:
            updates.append("ue_id = %s")
            params.append(ue_id)

        if code is not None:
            updates.append("code = %s")
            params.append(code)

        if slug is not None:
            updates.append("slug = %s")
            params.append(slug)

        if title is not None:
            updates.append("title = %s")
            params.append(title)

        if description is not None:
            updates.append("description = %s")
            params.append(description)

        if description_short is not None:
            updates.append("description_short = %s")
            params.append(description_short)

        if semester_no is not None:
            updates.append("semester_no = %s")
            params.append(semester_no)

        if year_no is not None:
            updates.append("year_no = %s")
            params.append(year_no)

        if ects is not None:
            updates.append("ects = %s")
            params.append(ects)

        if order_no is not None:
            updates.append("order_no = %s")
            params.append(order_no)

        if doc_mode is not None:
            updates.append("doc_mode = %s")
            params.append(doc_mode)

        if status is not None:
            updates.append("status = %s")
            params.append(status)

        if is_active is not None:
            updates.append("is_active = %s")
            params.append(is_active)

        if cover_asset_id is not None:
            updates.append("cover_asset_id = %s")
            params.append(cover_asset_id)

        if not updates:
            return

        params.append(course_id)

        sql = f"""
            UPDATE academics.courses
            SET {", ".join(updates)}
            WHERE id = %s
        """
        cur.execute(sql, params)

    @staticmethod
    def clear_course_tags(cur, course_id: int) -> None:
        cur.execute(
            """
            DELETE FROM academics.course_tag_links
            WHERE course_id = %s
            """,
            (course_id,),
        )

    @staticmethod
    def replace_course_tags(
        cur,
        *,
        course_id: int,
        tag_ids: Sequence[int],
    ) -> None:
        CourseRepo.clear_course_tags(cur, course_id)
        CourseRepo.attach_course_tags_bulk(cur, course_id=course_id, tag_ids=tag_ids)

    @staticmethod
    def update_course_cover_asset(
        cur,
        *,
        course_id: int,
        cover_asset_id: int,
    ) -> None:
        cur.execute(
            """
            UPDATE academics.courses
            SET cover_asset_id = %s
            WHERE id = %s
            """,
            (cover_asset_id, course_id),
        )

    @staticmethod
    def get_asset_by_id(cur, asset_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, storage_key, mime_type, created_at
            FROM media.assets
            WHERE id = %s
            LIMIT 1
            """,
            (asset_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "storage_key": row[1],
            "mime_type": row[2],
            "created_at": row[3],
        }
    
    @staticmethod
    def get_course_version_by_id(cur, version_id: int) -> Optional[Dict[str, Any]]:
        cur.execute("""
        SELECT id, course_id, version_no, version_label, status
                    FROM academics.course_versions
                    WHERE id=%s
                    LIMIT 1
        """,(version_id,),)
        row = cur.fetchone()
        if not row:
            return None
        
        return {
            "id": row[0],
            "course_id": row[1],
            "version_no": row[2],
            "version_label": row[3],
            "status": row[4]
        }
    
    @staticmethod
    def get_section_by_id(cur, section_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                course_id,
                version_id,
                parent_id,
                position,
                title,
                content_md,
                section_type,
                pedagogical_objectives,
                estimated_minutes,
                difficulty,
                created_at,
                updated_at
            FROM academics.sections
            WHERE id = %s
            LIMIT 1
            """,
            (section_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "course_id": row[1],
            "version_id": row[2],
            "parent_id": row[3],
            "position": row[4],
            "title": row[5],
            "content_md": row[6],
            "section_type": row[7],
            "pedagogical_objectives": row[8],
            "estimated_minutes": row[9],
            "difficulty": row[10],
            "created_at": row[11],
            "updated_at": row[12],
        }

    @staticmethod
    def delete_course(cur, course_id: int) -> bool:
        cur.execute("""
        DELETE FROM academics.courses WHERE id =%s RETURNING id
        """,(course_id,),)
        row = cur.fetchone()
        return row is not None
    
    @staticmethod
    def get_source_by_checksum(cur, checksum_md5: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                source_type,
                title,
                original_filename,
                storage_key,
                external_url,
                mime_type,
                file_size,
                page_count,
                language,
                year,
                doc_mode,
                checksum_md5,
                created_by,
                created_at
            FROM academics.sources
            WHERE checksum_md5 = %s
            LIMIT 1
            """,
            (checksum_md5,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "source_type": row[1],
            "title": row[2],
            "original_filename": row[3],
            "storage_key": row[4],
            "external_url": row[5],
            "mime_type": row[6],
            "file_size": row[7],
            "page_count": row[8],
            "language": row[9],
            "year": row[10],
            "doc_mode": row[11],
            "checksum_md5": row[12],
            "created_by": row[13],
            "created_at": row[14],
        }
    
    @staticmethod
    def get_asset_by_storage_key(cur, storage_key: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                kind,
                storage_key,
                original_name,
                mime_type,
                file_size,
                width_px,
                height_px,
                duration_ms,
                checksum_md5,
                alt_text,
                created_by,
                created_at
            FROM media.assets
            WHERE storage_key = %s
            LIMIT 1
            """,
            (storage_key,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "kind": row[1],
            "storage_key": row[2],
            "original_name": row[3],
            "mime_type": row[4],
            "file_size": row[5],
            "width_px": row[6],
            "height_px": row[7],
            "duration_ms": row[8],
            "checksum_md5": row[9],
            "alt_text": row[10],
            "created_by": row[11],
            "created_at": row[12],
        }

    @staticmethod
    def list_course_tags(cur) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                label,
                slug,
                description,
                created_at
            FROM academics.course_tags
            ORDER BY label ASC, id ASC
            """
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "label": row[1],
                "slug": row[2],
                "description": row[3],
                "created_at": row[4],
            }
            for row in rows
        ]

    @staticmethod
    def get_course_tag_by_id(cur, tag_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                label,
                slug,
                description,
                created_at
            FROM academics.course_tags
            WHERE id = %s
            LIMIT 1
            """,
            (tag_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "label": row[1],
            "slug": row[2],
            "description": row[3],
            "created_at": row[4],
        }

    @staticmethod
    def populate_source_pages(
        conn,
        *,
        source_id: int,
        pages: List[dict],
    ) -> int:
        """
        pages = [
            {"page_no": 1, "text": "...", "ocr_text": None},
            {"page_no": 2, "text": "...", "ocr_text": "..."},
        ]
        """
        try:
            with conn.cursor() as cur:
                created_count = 0

                for page in pages:
                    CourseRepo.create_source_page(
                        cur,
                        source_id=source_id,
                        page_no=page["page_no"],
                        text=page.get("text"),
                        ocr_text=page.get("ocr_text"),
                    )
                    created_count += 1

            conn.commit()
            return created_count

        except Exception:
            conn.rollback()
            raise

    @staticmethod
    def populate_source_media_assets(
        conn,
        *,
        source_id: int,
        assets: List[dict],
    ) -> int:
        """
        assets = [
            {
                "page_no": 1,
                "kind": "manual",
                "mime_type": "image/png",
                "data": b"...",
                "storage_key": None,
                "checksum_md5": None,
                "bbox": None,
                "width_px": None,
                "height_px": None,
                "caption": "schema.png"
            }
        ]
        """
        try:
            with conn.cursor() as cur:
                inserted_count = 0

                for asset in assets:
                    inserted_id = CourseRepo.create_page_media_asset(
                        cur,
                        source_id=source_id,
                        page_no=asset["page_no"],
                        kind=asset["kind"],
                        mime_type=asset["mime_type"],
                        data=asset.get("data"),
                        storage_key=asset.get("storage_key"),
                        checksum_md5=asset.get("checksum_md5"),
                        bbox=asset.get("bbox"),
                        width_px=asset.get("width_px"),
                        height_px=asset.get("height_px"),
                        caption=asset.get("caption"),
                    )
                    if inserted_id:
                        inserted_count += 1

            conn.commit()
            return inserted_count

        except Exception:
            conn.rollback()
            raise

    @staticmethod
    def delete_course_sections_by_version(cur, *, course_id: int, version_id: int) -> int:
        cur.execute(
            """
            DELETE FROM academics.sections
            WHERE course_id = %s
              AND version_id = %s
            RETURNING id
            """,
            (course_id, version_id),
        )
        rows = cur.fetchall()
        return len(rows)

    @staticmethod
    def create_source_page(
        cur,
        *,
        source_id: int,
        page_no: int,
        text: Optional[str],
        ocr_text: Optional[str] = None,
        word_count: Optional[int] = None,
        is_title_page: bool = False,
        layout_type: Optional[str] = None,
        aspect_ratio: Optional[float] = None,
    ) -> int:
        cur.execute(
            """
            INSERT INTO academics.source_pages (
                source_id,
                page_no,
                text,
                ocr_text,
                word_count,
                is_title_page,
                layout_type,
                aspect_ratio
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_id, page_no)
            DO UPDATE SET
                text = EXCLUDED.text,
                ocr_text = EXCLUDED.ocr_text,
                word_count = EXCLUDED.word_count,
                is_title_page = EXCLUDED.is_title_page,
                layout_type = EXCLUDED.layout_type,
                aspect_ratio = EXCLUDED.aspect_ratio
            RETURNING id
            """,
            (
                source_id,
                page_no,
                text,
                ocr_text,
                word_count,
                is_title_page,
                layout_type,
                aspect_ratio,
            ),
        )

        return cur.fetchone()[0]

    @staticmethod
    def create_page_media_asset(
    cur,
    *,
    source_id: int,
    page_no: int,
    kind: str,
    mime_type: str,
    data: Optional[bytes] = None,
    storage_key: Optional[str] = None,
    checksum_md5: Optional[str] = None,
    bbox: Optional[dict] = None,
    width_px: Optional[int] = None,
    height_px: Optional[int] = None,
    caption: Optional[str] = None,
    attached_section_id: Optional[int] = None,
    attachment_status: str = "PENDING",
) -> Optional[int]:
        if data is None and storage_key is None:
            raise ValueError("data ou storage_key est requis pour create_page_media_asset.")

        if data is not None and storage_key is not None:
            raise ValueError("data et storage_key ne peuvent pas etre fournis en meme temps.")

        final_md5 = checksum_md5

        if final_md5 is None and data is not None:
            final_md5 = hashlib.md5(data).hexdigest()

        if not final_md5:
            raise ValueError("checksum_md5 requis si data est absent.")

        cur.execute(
            """
            INSERT INTO academics.page_media_assets (
                source_id,
                page_no,
                kind,
                mime_type,
                storage_key,
                data,
                checksum_md5,
                bbox,
                width_px,
                height_px,
                caption,
                attached_section_id,
                attachment_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_id, checksum_md5)
            DO UPDATE SET
                attached_section_id = COALESCE(EXCLUDED.attached_section_id, academics.page_media_assets.attached_section_id),
                attachment_status = EXCLUDED.attachment_status
            RETURNING id
            """,
            (
                source_id,
                page_no,
                kind,
                mime_type,
                storage_key,
                psycopg2.Binary(data) if data is not None else None,
                final_md5,
                Json(bbox) if bbox is not None else None,
                width_px,
                height_px,
                caption,
                attached_section_id,
                attachment_status,
            ),
        )

        row = cur.fetchone()

        return int(row[0]) if row else None

    @staticmethod
    def get_source_by_id(cur, source_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                source_type,
                title,
                original_filename,
                storage_key,
                external_url,
                mime_type,
                file_size,
                page_count,
                language,
                year,
                doc_mode,
                checksum_md5,
                created_by,
                created_at
            FROM academics.sources
            WHERE id = %s
            LIMIT 1
            """,
            (source_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "source_type": row[1],
            "title": row[2],
            "original_filename": row[3],
            "storage_key": row[4],
            "external_url": row[5],
            "mime_type": row[6],
            "file_size": row[7],
            "page_count": row[8],
            "language": row[9],
            "year": row[10],
            "doc_mode": row[11],
            "checksum_md5": row[12],
            "created_by": row[13],
            "created_at": row[14],
        }

    @staticmethod
    def list_source_pages(cur, source_id: int) -> List[Dict[str, Any]]:
            cur.execute(
            """
            SELECT
                id,
                source_id,
                page_no,
                text,
                ocr_text,
                word_count,
                is_title_page,
                layout_type,
                aspect_ratio,
                created_at
            FROM academics.source_pages
            WHERE source_id = %s
            ORDER BY page_no ASC
            """,
            (source_id,),
        )

            rows = cur.fetchall()

            return [
                {
                    "id": row[0],
                    "source_id": row[1],
                    "page_no": row[2],
                    "text": row[3],
                    "ocr_text": row[4],
                    "word_count": row[5],
                    "is_title_page": row[6],
                    "layout_type": row[7],
                    "aspect_ratio": float(row[8]) if row[8] is not None else None,
                    "created_at": row[9],
                }
                for row in rows
            ]

    @staticmethod
    def list_source_media_assets(cur, source_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                source_id,
                page_no,
                kind,
                mime_type,
                storage_key,
                checksum_md5,
                bbox,
                width_px,
                height_px,
                caption,
                attached_section_id,
                attachment_status,
                created_at
            FROM academics.page_media_assets
            WHERE source_id = %s
            ORDER BY page_no ASC, id ASC
            """,
            (source_id,),
        )

        rows = cur.fetchall()

        return [
            {
                "id": row[0],
                "source_id": row[1],
                "page_no": row[2],
                "kind": row[3],
                "mime_type": row[4],
                "storage_key": row[5],
                "checksum_md5": row[6],
                "bbox": row[7],
                "width_px": row[8],
                "height_px": row[9],
                "caption": row[10],
                "attached_section_id": row[11],
                "attachment_status": row[12],
                "created_at": row[13],
            }
            for row in rows
        ]

    @staticmethod
    def get_source_file_by_source_id(cur, source_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                source_id,
                pdf_data,
                storage_mode,
                created_at
            FROM academics.source_files
            WHERE source_id = %s
            LIMIT 1
            """,
            (source_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "source_id": row[1],
            "pdf_data": bytes(row[2]) if row[2] is not None else None,
            "storage_mode": row[3],
            "created_at": row[4],
        }
    
    @staticmethod
    def update_source_metadata(
        cur,
        *,
        source_id: int,
        page_count: Optional[int],
        doc_mode: Optional[str],
        checksum_md5: Optional[str],
        file_size: Optional[int] = None,
        original_filename: Optional[str] = None,
        mime_type: Optional[str] = None,
    ) -> None:
        cur.execute(
            """
            UPDATE academics.sources
            SET
                page_count = COALESCE(%s, page_count),
                doc_mode = COALESCE(%s, doc_mode),
                checksum_md5 = COALESCE(%s, checksum_md5),
                file_size = COALESCE(%s, file_size),
                original_filename = COALESCE(%s, original_filename),
                mime_type = COALESCE(%s, mime_type)
            WHERE id = %s
            """,
            (
                page_count,
                doc_mode,
                checksum_md5,
                file_size,
                original_filename,
                mime_type,
                source_id,
            ),
        )

    @staticmethod
    def delete_manual_page_media_assets(cur, source_id: int) -> int:
        cur.execute(
            """
            DELETE FROM academics.page_media_assets
            WHERE source_id = %s
            AND kind = 'manual'
            RETURNING id
            """,
            (source_id,),
        )
        rows = cur.fetchall()
        return len(rows)
    
    @staticmethod
    def list_draft_courses(
        cur, *, page: int = 1, page_size: int = 20, q: Optional[str] = None
    ) -> Dict[str, Any]:
        where_clauses = ["c.status = 'DRAFT'"]
        params: List[Any] = []

        if q:
            where_clauses.append(
                """
                (
                    c.title ILIKE %s
                    OR c.description ILIKE %s
                    OR c.description_short ILIKE %s
                    OR ue.code ILIKE %s
                    OR ue.title ILIKE %s
                )
                """
            )
            like_q = f"%{q}%"
            params.extend([like_q, like_q, like_q, like_q, like_q])

        where_sql = "WHERE " + " AND ".join(where_clauses)

        count_sql = f"""
            SELECT COUNT(*)
            FROM academics.courses c
            JOIN academics.ue ue ON ue.id = c.ue_id
            {where_sql}
        """
        cur.execute(count_sql, params)
        total = cur.fetchone()[0]

        offset = (page - 1) * page_size
        list_params = params + [page_size, offset]

        list_sql = f"""
            SELECT
                c.id,
                c.ue_id,
                ue.code AS ue_code,
                c.code,
                c.slug,
                c.title,
                c.description_short,
                c.semester_no,
                c.year_no,
                c.ects,
                c.doc_mode,
                c.status,
                c.is_active,
                c.cover_asset_id,
                ma.storage_key AS cover_url,
                c.created_at,
                c.updated_at
            FROM academics.courses c
            JOIN academics.ue ue ON ue.id = c.ue_id
            LEFT JOIN media.assets ma ON ma.id = c.cover_asset_id
            {where_sql}
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, list_params)
        rows = cur.fetchall()

        items = []
        for row in rows:
            items.append({
                "id": row[0],
                "ue_id": row[1],
                "ue_code": row[2],
                "code": row[3],
                "slug": row[4],
                "title": row[5],
                "description_short": row[6],
                "semester_no": row[7],
                "year_no": row[8],
                "ects": row[9],
                "doc_mode": row[10],
                "status": row[11],
                "is_active": row[12],
                "cover_asset_id": row[13],
                "cover_url": row[14],
                "created_at": row[15],
                "updated_at": row[16],
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    
    @staticmethod
    def get_draft_course_by_id(cur, course_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                c.id,
                c.ue_id,
                ue.code AS ue_code,
                ue.title AS ue_title,
                c.code,
                c.slug,
                c.title,
                c.description,
                c.description_short,
                c.semester_no,
                c.year_no,
                c.ects,
                c.order_no,
                c.doc_mode,
                c.status,
                c.is_active,
                c.cover_asset_id,
                ma.storage_key AS cover_url,
                c.created_by,
                c.published_version_id,
                c.created_at,
                c.updated_at
            FROM academics.courses c
            JOIN academics.ue ue ON ue.id = c.ue_id
            LEFT JOIN media.assets ma ON ma.id = c.cover_asset_id
            WHERE c.id = %s
              AND c.status = 'DRAFT'
            LIMIT 1
            """,
            (course_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "ue_id": row[1],
            "ue_code": row[2],
            "ue_title": row[3],
            "code": row[4],
            "slug": row[5],
            "title": row[6],
            "description": row[7],
            "description_short": row[8],
            "semester_no": row[9],
            "year_no": row[10],
            "ects": row[11],
            "order_no": row[12],
            "doc_mode": row[13],
            "status": row[14],
            "is_active": row[15],
            "cover_asset_id": row[16],
            "cover_url": row[17],
            "created_by": row[18],
            "published_version_id": row[19],
            "created_at": row[20],
            "updated_at": row[21],
        }

    @staticmethod
    def publish_draft_course(
        cur,
        *,
        course_id: int,
        version_id: int,
    ) -> None:
        cur.execute(
            """
            UPDATE academics.courses
            SET status = 'PUBLISHED',
                published_version_id = %s
            WHERE id = %s
              AND status = 'DRAFT'
            """,
            (version_id, course_id),
        )

        cur.execute(
            """
            UPDATE academics.course_versions
            SET status = 'PUBLISHED',
                published_at = NOW()
            WHERE id = %s
            """,
            (version_id,),
        )

   
    @staticmethod
    def create_detected_heading(
        cur, *, source_id: int, page_no: int,
        heading_text: str, heading_level: int = 1,
        confidence: Optional[float] = None,
        is_validated: bool = False
    ) -> int:
        cur.execute("""
        INSERT INTO academics.detected_headings (
                    source_id, page_no, heading_text, 
                    heading_level, confidence, is_validated)
            VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (source_id, page_no, heading_text)
            DO UPDATE SET 
                    heading_level = EXCLUDED.heading_level,
                    confidence = EXCLUDED.confidence,
                    is_validated = EXCLUDED.is_validated
            RETURNING id
        """,(
          source_id,
            page_no,
            heading_text,
            heading_level,
            confidence,
            is_validated,  
        ))

        return cur.fetchone()[0]
    
    @staticmethod
    def list_detected_headings(cur, *, source_id: int) -> List[Dict[str, Any]]:
        cur.execute("""
        SELECT id, source_id, page_no, heading_text, heading_level, 
                    confidence, is_validated, created_at
                FROM academics.detected_headings
                    WHERE source_id = %s 
                ORDER BY page_no = ASC , heading_level ASC , id ASC
        """,(source_id))
        rows = cur.fetchall()

        return [
        {
            "id": row[0],
            "source_id": row[1],
            "page_no": row[2],
            "heading_text": row[3],
            "heading_level": row[4],
            "confidence": float(row[5]) if row[5] is not None else None,
            "is_validated": row[6],
            "created_at": row[7],
        }
        for row in rows
    ]

    @staticmethod
    def validate_detected_heading(
    cur,
    *,
    heading_id: int,
    is_validated: bool = True,
) -> None:
        cur.execute(
            """
            UPDATE academics.detected_headings
            SET is_validated = %s
            WHERE id = %s
            """,
            (is_validated, heading_id),
        )

@staticmethod
def create_digitization_job(
    cur,
    *,
    source_id: int,
    course_id: Optional[int],
    status: str = "QUEUED",
    step_results: Optional[Dict[str, Any]] = None,
) -> int:
    cur.execute(
        """
        INSERT INTO academics.digitization_jobs (
            source_id,
            course_id,
            status,
            step_results
        )
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (
            source_id,
            course_id,
            status,
            Json(step_results or {}),
        ),
    )

    return cur.fetchone()[0]


@staticmethod
def update_digitization_job(
    cur,
    *,
    job_id: int,
    status: str,
    step_results: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
    mark_started: bool = False,
    mark_done: bool = False,
) -> None:
    cur.execute(
        """
        UPDATE academics.digitization_jobs
        SET
            status = %s,
            step_results = COALESCE(%s, step_results),
            error_message = %s,
            started_at = CASE
                WHEN %s IS TRUE AND started_at IS NULL THEN NOW()
                ELSE started_at
            END,
            done_at = CASE
                WHEN %s IS TRUE THEN NOW()
                ELSE done_at
            END
        WHERE id = %s
        """,
        (
            status,
            Json(step_results) if step_results is not None else None,
            error_message,
            mark_started,
            mark_done,
            job_id,
        ),
    )


@staticmethod
def get_latest_digitization_job_by_source(
    cur,
    *,
    source_id: int,
) -> Optional[Dict[str, Any]]:
    cur.execute(
        """
        SELECT
            id,
            source_id,
            course_id,
            status,
            step_results,
            error_message,
            started_at,
            done_at,
            created_at
        FROM academics.digitization_jobs
        WHERE source_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT 1
        """,
        (source_id,),
    )

    row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "source_id": row[1],
        "course_id": row[2],
        "status": row[3],
        "step_results": row[4],
        "error_message": row[5],
        "started_at": row[6],
        "done_at": row[7],
        "created_at": row[8],
    }