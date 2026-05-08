from __future__ import annotations
import hashlib
import logging
import re
from  datetime import datetime
from typing import Any, Dict, List, Optional
import fitz
from utils.course import _inspect_pdf_type
from core.course_repo import CourseRepo
from schema.courses import (
    CourseCreatePayload,
    CourseCreateResult,
    CourseDetailResponse,
    CourseListResponse,
    ManualSlideMediaInput,
    CourseCoverUploadResponse,
    CourseSectionCreatePayload,
    CourseSectionCreateResult,
    CourseSectionsListResponse,
    CourseSectionResponse,
    CourseDeleteResponse,
    CourseTagItem, 
    CourseTagsListResponse, 
    SourcePageItem,
    SourcePagesListResponse,
    SourceMediaItem,
    SourceMediaListResponse,
    SourceReprocessResponse,
    CourseDraftListResponse,
    CourseDraftListItem,
    CourseDraftPublishResult
)
from utils.course import _inspect_pdf_type
from utils.file_storage import (
    build_storage_key,
    persist_file_bytes
)



class CourseService:
    @staticmethod
    def _slugify(value: str) -> str:
        value = value.strip().lower()
        value = re.sub(r"[^a-z0-9]+", "-", value)
        value = re.sub(r"-{2,}", "-", value)
        return value.strip("-")

    @staticmethod
    def _compute_md5(file_bytes: bytes) -> str:
        return hashlib.md5(file_bytes).hexdigest()

    @staticmethod
    def _build_cover_storage_key(filename: str, checksum_md5: str) -> str:
        return build_storage_key(
            folder="covers",
            filename=filename,
            checksum_md5=checksum_md5,
        )

    @staticmethod
    def _build_pdf_storage_key(filename: str, checksum_md5: str) -> str:
        safe_name = filename.strip().replace(" ", "-").lower()
        return f"/pdf/{checksum_md5[:12]}-{safe_name}"

    @staticmethod
    def _resolve_doc_mode(
        *,
        requested_doc_mode: str,
        pdf_bytes: bytes,
        forced_slide_mode: Optional[bool],
    ) -> str:
        if forced_slide_mode is True:
            return "SLIDE"

        if forced_slide_mode is False:
            return "CLASSIC"

        if requested_doc_mode in {"SLIDE", "CLASSIC", "SEMI_MANUAL", "MANUAL"}:
            # si tu veux laisser la main au frontend quand slide_mode n'est pas fourni
            return requested_doc_mode

        info = _inspect_pdf_type(pdf_bytes)

        slide_ratio = float(info.get("slide_ratio", 0.0) or 0.0)
        mean_ar = float(info.get("mean_aspect_ratio", 0.0) or 0.0)
        mean_words = float(info.get("mean_words_per_page", 0.0) or 0.0)
        mean_draws = float(info.get("mean_drawings_per_page", 0.0) or 0.0)

        is_slide_strong = (
            slide_ratio >= 0.60 and
            mean_ar >= 1.35 and
            mean_words <= 120 and
            mean_draws >= 4
        )

        is_classic_strong = (
            slide_ratio <= 0.20 and
            mean_ar <= 1.15 and
            mean_words >= 160 and
            mean_draws <= 4
        )

        if is_slide_strong:
            return "SLIDE"

        if is_classic_strong:
            return "CLASSIC"

        return "CLASSIC"

    @staticmethod
    def _extract_pdf_pages_text(pdf_bytes: bytes) -> list[dict]:
        pages = []
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        for idx, page in enumerate(doc, start=1):
            text = (page.get_text("text") or "").strip()
            words = text.split() if text else []
            
            # Détection du layout
            page_rect = page.rect
            aspect_ratio = round(page_rect.width / page_rect.height, 3) if page_rect.height else 0
            
            is_title_only = len(words) <= 12 and len(page.get_images()) == 0
            has_many_images = len(page.get_images()) >= 3
            
            if is_title_only:
                layout = "title_only"
            elif has_many_images:
                layout = "image_heavy"
            elif len(words) >= 200:
                layout = "content_only"
            elif text and len(words) < 80:
                layout = "title_content"
            else:
                layout = "unknown"
            
            pages.append({
                "page_no": idx,
                "text": text or None,
                "ocr_text": None,
                "word_count": len(words),
                "is_title_page": is_title_only,
                "layout_type": layout,
                "aspect_ratio": aspect_ratio,
            })
        
        doc.close()
        return pages

    @staticmethod
    def _resolve_or_create_tags(
        cur,
        *,
        course_id: int,
        tag_ids: List[int],
        new_tags: List[str],
    ) -> Dict[str, List[Any]]:
        final_tag_ids: List[int] = list(tag_ids)
        created_tag_labels: List[str] = []

        for tag_label in new_tags:
            existing = CourseRepo.get_course_tag_by_label(cur, tag_label)
            if existing:
                if existing["id"] not in final_tag_ids:
                    final_tag_ids.append(existing["id"])
                continue

            slug = CourseService._slugify(tag_label)
            tag_id = CourseRepo.create_course_tag(
                cur,
                label=tag_label,
                slug=slug,
                description=None,
            )
            final_tag_ids.append(tag_id)
            created_tag_labels.append(tag_label)

        CourseRepo.attach_course_tags_bulk(cur, course_id=course_id, tag_ids=final_tag_ids)

        return {
            "tag_ids": final_tag_ids,
            "created_tag_labels": created_tag_labels,
        }

    @staticmethod
    def _validate_pdf_bytes(pdf_bytes: bytes) -> int:
        if not isinstance(pdf_bytes, (bytes, bytearray)):
            raise ValueError("Le contenu PDF n'est pas un flux binaire valide.")

        pdf_bytes = bytes(pdf_bytes)

        if not pdf_bytes:
            raise ValueError("Le fichier PDF est vide.")

        if len(pdf_bytes) < 32:
            raise ValueError("Le fichier PDF est trop petit pour etre valide.")

        if not pdf_bytes.lstrip().startswith(b"%PDF-"):
            raise ValueError("Le fichier fourni n'est pas un PDF valide (signature PDF absente).")

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Impossible d'ouvrir le PDF: {str(exc)}")

        try:
            page_count = doc.page_count
        finally:
            doc.close()

        if page_count <= 0:
            raise ValueError("Le PDF ne contient aucune page exploitable.")

        return page_count

    @staticmethod
    def create_course(
        conn,
        *,
        payload: CourseCreatePayload,
        created_by: Optional[int],
        pdf_bytes: bytes,
        pdf_filename: str,
        pdf_mime_type: str = "application/pdf",
        pdf_page_count: Optional[int] = None,
        cover_bytes: Optional[bytes] = None,
        cover_filename: Optional[str] = None,
        cover_mime_type: Optional[str] = None,
        cover_width_px: Optional[int] = None,
        cover_height_px: Optional[int] = None,
        forced_slide_mode: Optional[bool] = None,
        manual_slide_media: Optional[List[ManualSlideMediaInput]] = None,
    ) -> CourseCreateResult:
        if not pdf_bytes:
            raise ValueError("Le fichier PDF est requis.")

        pdf_bytes = bytes(pdf_bytes)

        validated_page_count = CourseService._validate_pdf_bytes(pdf_bytes)

        slug = payload.slug or CourseService._slugify(payload.title)
        pdf_checksum_md5 = CourseService._compute_md5(pdf_bytes)
        pdf_storage_key = CourseService._build_pdf_storage_key(pdf_filename, pdf_checksum_md5)

        final_doc_mode = CourseService._resolve_doc_mode(
            requested_doc_mode=payload.doc_mode,
            pdf_bytes=pdf_bytes,
            forced_slide_mode=forced_slide_mode,
        )

        extracted_pages = CourseService._extract_pdf_pages_text(pdf_bytes)
        effective_page_count = pdf_page_count if pdf_page_count is not None else validated_page_count

        try:
            with conn.cursor() as cur:
                ue = CourseRepo.get_ue_by_code(cur, payload.ue_code)
                if not ue:
                    raise ValueError(f"UE introuvable pour le code '{payload.ue_code}'.")

                existing_by_slug = CourseRepo.find_course_by_slug(cur, slug)
                if existing_by_slug:
                    raise ValueError(f"Un cours existe deja avec le slug '{slug}'.")

                existing_by_code = CourseRepo.find_course_by_code_and_ue(cur, ue["id"], payload.code)
                if existing_by_code:
                    raise ValueError(
                        f"Un cours existe deja pour l'UE '{payload.ue_code}' avec le code '{payload.code}'."
                    )

                cover_asset_id: Optional[int] = None
                if cover_bytes and cover_filename:
                    cover_checksum_md5 = CourseService._compute_md5(cover_bytes)
                    cover_storage_key = CourseService._build_cover_storage_key(
                        cover_filename,
                        cover_checksum_md5,
                    )

                    persist_file_bytes(
                        storage_key=cover_storage_key,
                        file_bytes=cover_bytes,
                    )

                    existing_asset = CourseRepo.get_asset_by_storage_key(cur, cover_storage_key)
                    if existing_asset:
                        cover_asset_id = existing_asset["id"]
                    else:
                        cover_asset_id = CourseRepo.create_media_asset(
                            cur,
                            kind="image",
                            storage_key=cover_storage_key,
                            original_name=cover_filename,
                            mime_type=cover_mime_type or "image/jpeg",
                            file_size=len(cover_bytes),
                            width_px=cover_width_px,
                            height_px=cover_height_px,
                            checksum_md5=cover_checksum_md5,
                            alt_text=payload.title,
                            created_by=created_by,
                        )

                course_id = CourseRepo.create_course(
                    cur,
                    ue_id=ue["id"],
                    code=payload.code,
                    slug=slug,
                    title=payload.title,
                    description=payload.description,
                    description_short=payload.description_short,
                    semester_no=payload.semester_no,
                    year_no=payload.year_no,
                    ects=float(payload.ects) if payload.ects is not None else None,
                    order_no=payload.order_no,
                    doc_mode=final_doc_mode,
                    status=payload.status,
                    is_active=payload.is_active,
                    cover_asset_id=cover_asset_id,
                    created_by=created_by,
                )

                existing_source = CourseRepo.get_source_by_checksum(cur, pdf_checksum_md5)

                if existing_source:
                    source_id = existing_source["id"]

                    # On remet a jour les metadonnees source si besoin
                    CourseRepo.update_source_metadata(
                        cur,
                        source_id=source_id,
                        page_count=effective_page_count,
                        doc_mode=final_doc_mode,
                        checksum_md5=pdf_checksum_md5,
                        file_size=len(pdf_bytes),
                        original_filename=pdf_filename,
                        mime_type=pdf_mime_type,
                    )

                    # On s'assure qu'un vrai PDF est bien stocke / remplace si besoin
                    CourseRepo.insert_source_file(
                        cur,
                        source_id=source_id,
                        pdf_data=pdf_bytes,
                        storage_mode="DB",
                    )
                else:
                    source_id = CourseRepo.create_source(
                        cur,
                        source_type=payload.source_type,
                        title=payload.title,
                        original_filename=pdf_filename,
                        storage_key=pdf_storage_key,
                        external_url=None,
                        mime_type=pdf_mime_type,
                        file_size=len(pdf_bytes),
                        page_count=effective_page_count,
                        language=payload.language,
                        year=payload.year_no,
                        doc_mode=final_doc_mode,
                        checksum_md5=pdf_checksum_md5,
                        created_by=created_by,
                    )

                    CourseRepo.insert_source_file(
                        cur,
                        source_id=source_id,
                        pdf_data=pdf_bytes,
                        storage_mode="DB",
                    )

                pages_created_count = 0
                for page in extracted_pages:
                    CourseRepo.create_source_page(
                        cur,
                        source_id=source_id,
                        page_no=page["page_no"],
                        text=page.get("text"),
                        ocr_text=page.get("ocr_text"),
                    )
                    pages_created_count += 1

                published_at = datetime.utcnow() if payload.status == "PUBLISHED" else None

                version_id = CourseRepo.create_course_version(
                    cur,
                    course_id=course_id,
                    version_no=1,
                    version_label=payload.version_label,
                    status=payload.status,
                    changelog="Version initiale",
                    published_at=published_at,
                    created_by=created_by,
                )

                if payload.status == "PUBLISHED":
                    CourseRepo.set_published_version(
                        cur,
                        course_id=course_id,
                        version_id=version_id,
                    )

                CourseRepo.create_course_source_link(
                    cur,
                    course_id=course_id,
                    version_id=version_id,
                    source_id=source_id,
                    role=payload.source_role,
                    doc_mode=final_doc_mode,
                    images_policy=payload.images_policy,
                    language=payload.language,
                    is_primary=True,
                )

                tag_result = CourseService._resolve_or_create_tags(
                    cur,
                    course_id=course_id,
                    tag_ids=payload.tag_ids,
                    new_tags=payload.new_tags,
                )

                manual_images_count = 0
                if manual_slide_media:
                    for item in manual_slide_media:
                        inserted_id = CourseRepo.create_page_media_asset(
                            cur,
                            source_id=source_id,
                            page_no=item.page_no,
                            kind="manual",
                            mime_type=item.content_type or "image/png",
                            data=item.data,
                            storage_key=None,
                            checksum_md5=None,
                            bbox=None,
                            width_px=None,
                            height_px=None,
                            caption=item.filename or item.field_name,
                        )
                        if inserted_id:
                            manual_images_count += 1

                created_sections_count = 0

                result = CourseCreateResult(
                    ok=True,
                    course_id=course_id,
                    ue_id=ue["id"],
                    source_id=source_id,
                    version_id=version_id,
                    cover_asset_id=cover_asset_id,
                    doc_mode=final_doc_mode,
                    status=payload.status,
                    created_sections_count=created_sections_count,
                    attached_tag_ids=tag_result["tag_ids"],
                    created_tag_labels=tag_result["created_tag_labels"],
                    pdf_pages=effective_page_count,
                    source_checksum_md5=pdf_checksum_md5,
                    manual_images_count=manual_images_count,
                )

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise
        
    @staticmethod
    def get_course_detail(conn, course_id: int) -> CourseDetailResponse:
        with conn.cursor() as cur:
            course = CourseRepo.get_course_by_id(cur, course_id)
            if not course:
                raise ValueError(f"Cours introuvable pour l'id {course_id}.")

            tags = CourseRepo.get_course_tags(cur, course_id)
            versions = CourseRepo.get_course_versions(cur, course_id)
            sources = CourseRepo.get_course_sources(cur, course_id)
            sections = CourseRepo.get_course_sections(
                cur,
                course_id=course_id,
                version_id=course.get("published_version_id"),
            )

            return CourseDetailResponse(
                **course,
                tags=tags,
                versions=versions,
                sources=sources,
                sections=sections,
            )
        
    @staticmethod
    def list_courses(
       conn,
        *,
        page: int = 1,
        page_size: int = 20,
        ue_id: Optional[int] = None,
        semester_no: Optional[int] = None,
        year_no: Optional[int] = None,
        status: Optional[str] = None,
        is_active: Optional[bool] = None,
        q: Optional[str] = None,
        tag_ids: Optional[List[int]] = None, 
    ) -> CourseListResponse:
        with conn.cursor() as cur:
            result = CourseRepo.list_courses(
                cur,
                page=page,
                page_size=page_size,
                ue_id=ue_id,
                semester_no=semester_no,
                year_no=year_no,
                status=status,
                is_active=is_active,
                q=q,
                tag_ids=tag_ids,
            )
            return CourseListResponse(**result)
        
    @staticmethod
    def update_course(
        conn,
        *,
        course_id: int,
        ue_code: Optional[str] = None,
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
        tag_ids: Optional[List[int]] = None,
        new_tags: Optional[List[str]] = None,
    ) -> CourseDetailResponse:
        try: 
            with conn.cursor() as cur:
                existing = CourseRepo.get_course_by_id(cur, course_id)
                if not existing:
                    raise ValueError(f"Cours introuvable pour l'id {course_id}.")

                ue_id = None
                if ue_code is not None:
                    ue = CourseRepo.get_ue_by_code(cur, ue_code)
                    if not ue:
                        raise ValueError(f"UE introuvable pour le code '{ue_code}'.")
                    ue_id = ue["id"]

                final_slug = slug
                if final_slug is None and title is not None:
                    final_slug = CourseService._slugify(title)

                if final_slug and final_slug != existing.get("slug"):
                    duplicate_slug = CourseRepo.find_course_by_slug(cur, final_slug)
                    if duplicate_slug and duplicate_slug["id"] != course_id:
                        raise ValueError(f"Un autre cours existe deja avec le slug '{final_slug}'.")

                if code is not None:
                    target_ue_id = ue_id or existing["ue_id"]
                    duplicate_code = CourseRepo.find_course_by_code_and_ue(cur, target_ue_id, code)
                    if duplicate_code and duplicate_code["id"] != course_id:
                        raise ValueError(
                            f"Un autre cours existe deja avec le code '{code}' pour cette UE."
                        )

                CourseRepo.update_course(
                    cur,
                    course_id=course_id,
                    ue_id=ue_id,
                    code=code,
                    slug=final_slug,
                    title=title,
                    description=description,
                    description_short=description_short,
                    semester_no=semester_no,
                    year_no=year_no,
                    ects=ects,
                    order_no=order_no,
                    doc_mode=doc_mode,
                    status=status,
                    is_active=is_active,
                    cover_asset_id=cover_asset_id,
                )

                if tag_ids is not None or new_tags is not None:
                    resolved_tag_ids = list(tag_ids or [])
                    created_tag_labels: List[str] = []

                    for tag_label in (new_tags or []):
                        existing_tag = CourseRepo.get_course_tag_by_label(cur, tag_label)
                        if existing_tag:
                            if existing_tag["id"] not in resolved_tag_ids:
                                resolved_tag_ids.append(existing_tag["id"])
                            continue

                        created_tag_id = CourseRepo.create_course_tag(
                            cur,
                            label=tag_label,
                            slug=CourseService._slugify(tag_label),
                            description=None,
                        )
                        resolved_tag_ids.append(created_tag_id)
                        created_tag_labels.append(tag_label)

                    CourseRepo.replace_course_tags(
                        cur,
                        course_id=course_id,
                        tag_ids=resolved_tag_ids,
                    )

            conn.commit()
            return CourseService.get_course_detail(conn, course_id)

        except Exception:
         conn.rollback()

    @staticmethod
    def upload_course_cover(
        conn,
        *,
        course_id: int,
        created_by: Optional[int],
        cover_bytes: bytes,
        cover_filename: str,
        cover_mime_type: str = "image/jpeg",
        cover_width_px: Optional[int] = None,
        cover_height_px: Optional[int] = None,
    ) -> CourseCoverUploadResponse:
        if not cover_bytes:
            raise ValueError("Le fichier cover est requis.")

        try:
            with conn.cursor() as cur:
                course = CourseRepo.get_course_by_id(cur, course_id)
                if not course:
                    raise ValueError(f"Cours introuvable pour l'id {course_id}.")

                cover_checksum_md5 = CourseService._compute_md5(cover_bytes)
                cover_storage_key = CourseService._build_cover_storage_key(
                    cover_filename,
                    cover_checksum_md5,
                )

                persist_file_bytes(
                    storage_key=cover_storage_key,
                    file_bytes=cover_bytes,
                )

                existing_asset = CourseRepo.get_asset_by_storage_key(cur, cover_storage_key)

                if existing_asset:
                    cover_asset_id = existing_asset["id"]
                else:
                    cover_asset_id = CourseRepo.create_media_asset(
                        cur,
                        kind="image",
                        storage_key=cover_storage_key,
                        original_name=cover_filename,
                        mime_type=cover_mime_type,
                        file_size=len(cover_bytes),
                        width_px=cover_width_px,
                        height_px=cover_height_px,
                        checksum_md5=cover_checksum_md5,
                        alt_text=course["title"],
                        created_by=created_by,
                    )

                CourseRepo.update_course_cover_asset(
                    cur,
                    course_id=course_id,
                    cover_asset_id=cover_asset_id,
                )

                asset = CourseRepo.get_asset_by_id(cur, cover_asset_id)
                result = CourseCoverUploadResponse(
                    ok=True,
                    course_id=course_id,
                    cover_asset_id=cover_asset_id,
                    cover_url=asset["storage_key"] if asset else None,
                )

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise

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
                difficulty
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
            ),
        )
        return cur.fetchone()[0]



    @staticmethod
    def list_course_sections(
        conn,
        *,
        course_id: int,
        version_id: Optional[int] = None,
    ) -> CourseSectionsListResponse:
        with conn.cursor() as cur:
            course = CourseRepo.get_course_by_id(cur, course_id)
            if not course:
                raise ValueError(f"Cours introuvable pour l'id {course_id}.")

            if version_id is not None:
                version = CourseRepo.get_course_version_by_id(cur, version_id)
                if not version:
                    raise ValueError(f"Version introuvable pour l'id {version_id}.")
                if version["course_id"] != course_id:
                    raise ValueError("La version ne correspond pas au cours demande.")

            sections = CourseRepo.get_course_sections(
                cur,
                course_id=course_id,
                version_id=version_id,
            )

            items = [CourseSectionResponse(**section) for section in sections]

            return CourseSectionsListResponse(
                course_id=course_id,
                version_id=version_id,
                items=items,
            )
            
    @staticmethod
    def create_course_section(
        conn,
        *,
        course_id: int,
        payload: CourseSectionCreatePayload,
    ) -> CourseSectionCreateResult:
        try:
            with conn.cursor() as cur:
                course = CourseRepo.get_course_by_id(cur, course_id)
                if not course:
                    raise ValueError(f"Cours introuvable pour l'id {course_id}.")

                version = CourseRepo.get_course_version_by_id(cur, payload.version_id)
                if not version:
                    raise ValueError(f"Version introuvable pour l'id {payload.version_id}.")

                if version["course_id"] != course_id:
                    raise ValueError("La version ne correspond pas au cours demande.")

                if payload.parent_id is not None:
                    parent_section = CourseRepo.get_section_by_id(cur, payload.parent_id)
                    if not parent_section:
                        raise ValueError(f"Section parente introuvable pour l'id {payload.parent_id}.")
                    if parent_section["course_id"] != course_id:
                        raise ValueError("La section parente ne correspond pas au cours demande.")
                    if parent_section["version_id"] != payload.version_id:
                        raise ValueError("La section parente ne correspond pas a la version demandee.")

                section_id = CourseRepo.create_section(
                    cur,
                    course_id=course_id,
                    version_id=payload.version_id,
                    parent_id=payload.parent_id,
                    position=payload.position,
                    title=payload.title,
                    content_md=payload.content_md,
                    section_type=payload.section_type,
                    pedagogical_objectives=payload.pedagogical_objectives,
                    estimated_minutes=payload.estimated_minutes,
                    difficulty=payload.difficulty,
                )

                result = CourseSectionCreateResult(
                    ok=True,
                    course_id=course_id,
                    version_id=payload.version_id,
                    section_id=section_id,
                )

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise

    @staticmethod
    def delete_course(conn, * , course_id: int ) -> CourseDeleteResponse:
        try:
            with conn.cursor() as cur:
                existing = CourseRepo.get_course_by_id(cur, course_id)
                if not existing:
                    raise ValueError(f"Cours introuvable pour l'id {course_id}")
                
                deleted = CourseRepo.delete_course(cur, course_id)

                result = CourseDeleteResponse(
                    ok=True,
                    deleted=deleted,
                    course_id=course_id
                )
            conn.commit()
            return result
        except Exception:
            conn.rollback()
            raise
    
    @staticmethod
    def list_course_tags(conn) -> CourseTagsListResponse :
        with conn.cursor ()  as cur:
            tags =CourseRepo.list_course_tags(cur)
            items = [CourseTagItem(**tag) for tag in tags]

            return CourseTagsListResponse(
                items= items,
                total= len(items)
            )
        
    @staticmethod
    def list_source_pages(
        conn,
        *,
        source_id: int,
    ) -> SourcePagesListResponse:
        with conn.cursor() as cur:
            source = CourseRepo.get_source_by_id(cur, source_id)
            if not source:
                raise ValueError(f"Source introuvable pour l'id {source_id}.")

            pages = CourseRepo.list_source_pages(cur, source_id)
            items = [SourcePageItem(**page) for page in pages]

            return SourcePagesListResponse(
                source_id=source_id,
                items=items,
                total=len(items),
            )

    @staticmethod
    def list_source_media(
        conn,
        *,
        source_id: int,
    ) -> SourceMediaListResponse:
        with conn.cursor() as cur:
            source = CourseRepo.get_source_by_id(cur, source_id)
            if not source:
                raise ValueError(f"Source introuvable pour l'id {source_id}.")

            media = CourseRepo.list_source_media_assets(cur, source_id)
            items = [SourceMediaItem(**item) for item in media]

            return SourceMediaListResponse(
                source_id=source_id,
                items=items,
                total=len(items),
            )
        
    @staticmethod
    def reprocess_source_content(
        conn,
        *,
        source_id: int,
        uploaded_pdf_bytes: Optional[bytes] = None,
        uploaded_pdf_filename: Optional[str] = None,
        uploaded_pdf_mime_type: Optional[str] = None,
        forced_slide_mode: Optional[bool] = None,
        requested_doc_mode: str = "CLASSIC",
        manual_slide_media: Optional[List[ManualSlideMediaInput]] = None,
    ) -> SourceReprocessResponse:
        try:
            with conn.cursor() as cur:
                source = CourseRepo.get_source_by_id(cur, source_id)
                if not source:
                    raise ValueError(f"Source introuvable pour l'id {source_id}.")

                used_uploaded_pdf = uploaded_pdf_bytes is not None

                if used_uploaded_pdf:
                    pdf_bytes = bytes(uploaded_pdf_bytes)
                    pdf_filename = uploaded_pdf_filename or source.get("original_filename") or "document.pdf"
                    pdf_mime_type = uploaded_pdf_mime_type or source.get("mime_type") or "application/pdf"
                else:
                    source_file = CourseRepo.get_source_file_by_source_id(cur, source_id)
                    if not source_file:
                        raise ValueError(f"Aucun fichier PDF stocke pour la source {source_id}.")

                    pdf_bytes = source_file.get("pdf_data")
                    if pdf_bytes is None:
                        raise ValueError(f"Le PDF stocke pour la source {source_id} est introuvable.")

                    pdf_bytes = bytes(pdf_bytes)

                    if not pdf_bytes:
                        raise ValueError(f"Le PDF stocke pour la source {source_id} est vide.")

                    pdf_filename = source.get("original_filename") or "document.pdf"
                    pdf_mime_type = source.get("mime_type") or "application/pdf"

                page_count = CourseService._validate_pdf_bytes(pdf_bytes)
                checksum_md5 = CourseService._compute_md5(pdf_bytes)

                final_doc_mode = CourseService._resolve_doc_mode(
                    requested_doc_mode=requested_doc_mode,
                    pdf_bytes=pdf_bytes,
                    forced_slide_mode=forced_slide_mode,
                )

                extracted_pages = CourseService._extract_pdf_pages_text(pdf_bytes)

                if used_uploaded_pdf:
                    CourseRepo.insert_source_file(
                        cur,
                        source_id=source_id,
                        pdf_data=pdf_bytes,
                        storage_mode="DB",
                    )

                CourseRepo.update_source_metadata(
                    cur,
                    source_id=source_id,
                    page_count=page_count,
                    doc_mode=final_doc_mode,
                    checksum_md5=checksum_md5,
                    file_size=len(pdf_bytes),
                    original_filename=pdf_filename,
                    mime_type=pdf_mime_type,
                )

                pages_updated = 0
                for page in extracted_pages:
                    CourseRepo.create_source_page(
                        cur,
                        source_id=source_id,
                        page_no=page["page_no"],
                        text=page.get("text"),
                        ocr_text=page.get("ocr_text"),
                    )
                    pages_updated += 1

                CourseRepo.delete_manual_page_media_assets(cur, source_id)

                media_inserted = 0
                if manual_slide_media:
                    for item in manual_slide_media:
                        inserted_id = CourseRepo.create_page_media_asset(
                            cur,
                            source_id=source_id,
                            page_no=item.page_no,
                            kind="manual",
                            mime_type=item.content_type or "image/png",
                            data=item.data,
                            storage_key=None,
                            checksum_md5=None,
                            bbox=None,
                            width_px=None,
                            height_px=None,
                            caption=item.filename or item.field_name,
                        )
                        if inserted_id:
                            media_inserted += 1

                result = SourceReprocessResponse(
                    ok=True,
                    source_id=source_id,
                    pages_updated=pages_updated,
                    media_inserted=media_inserted,
                    checksum_md5=checksum_md5,
                    page_count=page_count,
                    used_uploaded_pdf=used_uploaded_pdf,
                )

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise
        
    @staticmethod
    def create_draft_course(
        conn,
        *,
        payload,
        created_by: Optional[int],
        pdf_bytes: bytes,
        pdf_filename: str,
        pdf_mime_type: str = "application/pdf",
        cover_bytes: Optional[bytes] = None,
        cover_filename: Optional[str] = None,
        cover_mime_type: Optional[str] = None,
        forced_slide_mode: Optional[bool] = None,
        manual_slide_media: Optional[List[ManualSlideMediaInput]] = None,
    ):
        payload.status = "DRAFT"
        return CourseService.create_course(
            conn,
            payload=payload,
            created_by=created_by,
            pdf_bytes=pdf_bytes,
            pdf_filename=pdf_filename,
            pdf_mime_type=pdf_mime_type,
            pdf_page_count=None,
            cover_bytes=cover_bytes,
            cover_filename=cover_filename,
            cover_mime_type=cover_mime_type,
            cover_width_px=None,
            cover_height_px=None,
            forced_slide_mode=forced_slide_mode,
            manual_slide_media=manual_slide_media,
        )

    @staticmethod
    def list_draft_courses(
        conn,
        *,
        page: int = 1,
        page_size: int = 20,
        q: Optional[str] = None,
    ) -> CourseDraftListResponse:
        with conn.cursor() as cur:
            result = CourseRepo.list_draft_courses(
                cur,
                page=page,
                page_size=page_size,
                q=q,
            )
            return CourseDraftListResponse(**result)

    @staticmethod
    def get_draft_course_detail(conn, course_id: int) -> CourseDetailResponse:
        with conn.cursor() as cur:
            course = CourseRepo.get_draft_course_by_id(cur, course_id)
            if not course:
                raise ValueError(f"Draft introuvable pour l'id {course_id}.")

            tags = CourseRepo.get_course_tags(cur, course_id)
            versions = CourseRepo.get_course_versions(cur, course_id)
            sources = CourseRepo.get_course_sources(cur, course_id)
            sections = CourseRepo.get_course_sections(
                cur,
                course_id=course_id,
                version_id=course.get("published_version_id"),
            )

            return CourseDetailResponse(
                **course,
                tags=tags,
                versions=versions,
                sources=sources,
                sections=sections,
            )

    @staticmethod
    def update_draft_course(
        conn,
        *,
        course_id: int,
        **kwargs,
    ) -> CourseDetailResponse:
        existing = CourseService.get_draft_course_detail(conn, course_id)
        if existing.status != "DRAFT":
            raise ValueError("Seuls les drafts peuvent etre modifies via cette route.")

        return CourseService.update_course(
            conn,
            course_id=course_id,
            **kwargs,
        )

    @staticmethod
    def publish_draft_course(
        conn,
        *,
        course_id: int,
    ) -> CourseDraftPublishResult:
        try:
            with conn.cursor() as cur:
                course = CourseRepo.get_draft_course_by_id(cur, course_id)
                if not course:
                    raise ValueError(f"Draft introuvable pour l'id {course_id}.")

                versions = CourseRepo.get_course_versions(cur, course_id)
                if not versions:
                    raise ValueError("Aucune version disponible pour ce draft.")

                target_version = versions[0]

                CourseRepo.publish_draft_course(
                    cur,
                    course_id=course_id,
                    version_id=target_version["id"],
                )

                result = CourseDraftPublishResult(
                    ok=True,
                    course_id=course_id,
                    version_id=target_version["id"],
                    previous_status="DRAFT",
                    new_status="PUBLISHED",
                )

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise