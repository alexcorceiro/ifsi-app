from __future__ import annotations
from typing import List, Optional
import re
from fastapi import File, Form, HTTPException, Query, Request, UploadFile, Depends
from fastapi.responses import JSONResponse
from utils.auth import get_current_user
from database.connection import get_db_connection
from schema.courses import CourseCreatePayload, ManualSlideMediaInput, CourseSectionCreatePayload
from api.services.service_courses.course_service import CourseService
import hashlib
import logging

def _parse_bool(value: Optional[str], default: Optional[bool] = None) -> Optional[bool]:
    if value is None:
        return default

    s = str(value).strip().lower()
    if s == "":
        return default

    if s in {"1", "true", "yes", "y", "on"}:
        return True

    if s in {"0", "false", "no", "n", "off"}:
        return False

    raise HTTPException(status_code=422, detail=f"Valeur booleenne invalide: {value!r}")

async def _extract_manual_slide_media(request: Request) -> List[ManualSlideMediaInput]:
    form = await request.form()
    pattern = re.compile(r"^img_p(\d+)(?:_(\d+))?$")

    items: List[ManualSlideMediaInput] = []

    for key, value in form.items():
        match = pattern.match(str(key))
        if not match:
            continue

        if not hasattr(value, "filename") or not hasattr(value, "read"):
            continue

        page_no = int(match.group(1))
        index = int(match.group(2)) if match.group(2) else 1

        data = await value.read()

        try:
            await value.seek(0)
        except Exception:
            pass

        if not data:
            continue

        items.append(
            ManualSlideMediaInput(
                page_no=page_no,
                index=index,
                field_name=str(key),
                filename=getattr(value, "filename", None),
                content_type=getattr(value, "content_type", None),
                data=data,
            )
        )

    items.sort(key=lambda x: (x.page_no, x.index))
    return items

async def create_course(
    request: Request,
    pdf_file: UploadFile = File(...),
    ue_code: str = Form(...),
    code: str = Form(...),
    title: str = Form(...),
    slug: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    description: Optional[str] = Form(None),
    description_short: Optional[str] = Form(None),
    semester_no: Optional[int] = Form(None),
    year_no: Optional[int] = Form(None),
    ects: Optional[float] = Form(None),
    order_no: int = Form(0),
    slide_mode: Optional[str] = Form(None),
    doc_mode: str = Form("CLASSIC"),
    status: str = Form("DRAFT"),
    is_active: str = Form("true"),
    version_label: str = Form("v1.0"),
    source_type: str = Form("UPLOAD"),
    source_role: str = Form("PRIMARY"),
    images_policy: str = Form("AUTO"),
    language: Optional[str] = Form("fr"),
    create_sections: str = Form("false"),
    tag_ids: Optional[str] = Form(None),
    new_tags: Optional[str] = Form(None),
    cover_file: Optional[UploadFile] = File(None),
    
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        pdf_bytes = await pdf_file.read()
        if not pdf_bytes:
            raise HTTPException(status_code=400, detail="Fichier PDF vide ou non recu.")
        
        logger = logging.getLogger(__name__)

        logger.info(
            "create_course controller: filename=%s content_type=%s size=%s md5=%s first16=%s",
            pdf_file.filename,
            pdf_file.content_type,
            len(pdf_bytes) if pdf_bytes else 0,
            hashlib.md5(pdf_bytes).hexdigest() if pdf_bytes else None,
            pdf_bytes[:16].hex() if pdf_bytes else None,
        )

        cover_bytes: Optional[bytes] = None
        if cover_file is not None:
            cover_bytes = await cover_file.read()
            if not cover_bytes:
                cover_bytes = None

        parsed_slide_mode = _parse_bool(slide_mode, default=None)
        parsed_is_active = _parse_bool(is_active, default=True)
        parsed_create_sections = _parse_bool(create_sections, default=False)
        manual_slide_media = await _extract_manual_slide_media(request)

        parsed_tag_ids: List[int] = []
        if tag_ids:
            try:
                parsed_tag_ids = [int(x.strip()) for x in tag_ids.split(",") if x.strip()]
            except ValueError:
                raise HTTPException(
                    status_code=422,
                    detail="Le champ tag_ids doit etre une liste d identifiants separes par des virgules.",
                )

        parsed_new_tags: List[str] = []
        if new_tags:
            parsed_new_tags = [x.strip() for x in new_tags.split(",") if x.strip()]

        payload = CourseCreatePayload(
            ue_code=ue_code,
            code=code,
            title=title,
            slug=slug,
            description=description,
            description_short=description_short,
            semester_no=semester_no,
            year_no=year_no,
            ects=ects,
            order_no=order_no,
            doc_mode=doc_mode,
            status=status,
            is_active=parsed_is_active is True,
            version_label=version_label,
            source_type=source_type,
            source_role=source_role,
            images_policy=images_policy,
            language=language,
            create_sections=parsed_create_sections is True,
            tag_ids=parsed_tag_ids,
            new_tags=parsed_new_tags,
        )

        created_by = int(current_user["id"])

        result = CourseService.create_course(
        conn,
        payload=payload,
        created_by=created_by,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_file.filename or "document.pdf",
        pdf_mime_type=pdf_file.content_type or "application/pdf",
        pdf_page_count=None,
        cover_bytes=cover_bytes,
        cover_filename=cover_file.filename if cover_file else None,
        cover_mime_type=cover_file.content_type if cover_file else None,
        cover_width_px=None,
        cover_height_px=None,
        forced_slide_mode=parsed_slide_mode,
        manual_slide_media=manual_slide_media,
    )
        return JSONResponse(status_code=201, content=result.model_dump())

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def get_course_detail(course_id: int):
    conn = None

    try: 
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="connexion DB impossible")
        
        result = CourseService.get_course_detail(conn, course_id)
        return JSONResponse(status_code=201, content=result.model_dump(mode="json"))
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def list_courses(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    ue_id: Optional[int] = Query(None),
    semester_no: Optional[int] = Query(None, ge=1, le=6),
    year_no: Optional[int] = Query(None, ge=1, le=3),
    status: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    q: Optional[str] = Query(None),
    tag_ids: Optional[str] = Query(None),
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        parsed_tag_ids: Optional[List[int]] = None
        if tag_ids:
            try:
                parsed_tag_ids = [
                    int(x.strip())
                    for x in tag_ids.split(",")
                    if x.strip()
                ]
            except ValueError:
                raise HTTPException(
                    status_code=422,
                    detail="Le parametre tag_ids doit etre une liste d'identifiants separes par des virgules.",
                )

        result = CourseService.list_courses(
            conn,
            page=page,
            page_size=page_size,
            ue_id=ue_id,
            semester_no=semester_no,
            year_no=year_no,
            status=status,
            is_active=is_active,
            q=q,
            tag_ids=parsed_tag_ids,
        )

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


async def update_course(
    course_id: int,
    ue_code: Optional[str] = Form(None),
    code: Optional[str] = Form(None),
    slug: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    description_short: Optional[str] = Form(None),
    semester_no: Optional[int] = Form(None),
    year_no: Optional[int] = Form(None),
    ects: Optional[float] = Form(None),
    order_no: Optional[int] = Form(None),
    doc_mode: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    is_active: Optional[str] = Form(None),
    cover_asset_id: Optional[int] = Form(None),
    tag_ids: Optional[str] = Form(None),
    new_tags: Optional[str] = Form(None),
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        parsed_tag_ids: Optional[List[int]] = None
        if tag_ids is not None:
            try:
                parsed_tag_ids = [
                    int(x.strip())
                    for x in tag_ids.split(",")
                    if x.strip()
                ]
            except ValueError:
                raise HTTPException(
                    status_code=422,
                    detail="Le champ tag_ids doit etre une liste d'identifiants separes par des virgules.",
                )

        parsed_new_tags: Optional[List[str]] = None
        if new_tags is not None:
            parsed_new_tags = [
                x.strip()
                for x in new_tags.split(",")
                if x.strip()
            ]

        parsed_is_active: Optional[bool] = None
        if is_active is not None:
            parsed_is_active = _parse_bool(is_active, default=None)

        result = CourseService.update_course(
            conn,
            course_id=course_id,
            ue_code=ue_code,
            code=code,
            slug=slug,
            title=title,
            description=description,
            description_short=description_short,
            semester_no=semester_no,
            year_no=year_no,
            ects=ects,
            order_no=order_no,
            doc_mode=doc_mode,
            status=status,
            is_active=parsed_is_active,
            cover_asset_id=cover_asset_id,
            tag_ids=parsed_tag_ids,
            new_tags=parsed_new_tags,
        )

        return JSONResponse(status_code=200, content=result.model_dump())

    except HTTPException:
        raise
    except ValueError as exc:
        message = str(exc)
        if "introuvable" in message.lower():
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=422, detail=message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def upload_course_cover(
    course_id: int,
    cover_file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        cover_bytes = await cover_file.read()
        if not cover_bytes:
            raise HTTPException(status_code=400, detail="Fichier cover vide ou non recu.")

        created_by = int(current_user["id"])

        result = CourseService.upload_course_cover(
            conn,
            course_id=course_id,
            created_by=created_by,
            cover_bytes=cover_bytes,
            cover_filename=cover_file.filename or "cover.jpg",
            cover_mime_type=cover_file.content_type or "image/jpeg",
            cover_width_px=None,
            cover_height_px=None,
        )

        return JSONResponse(status_code=200, content=result.model_dump())

    except HTTPException:
        raise
    except ValueError as exc:
        message = str(exc)
        if "introuvable" in message.lower():
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=422, detail=message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def create_course_section(
    course_id: int,
    payload: CourseSectionCreatePayload,
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.create_course_section(
            conn,
            course_id=course_id,
            payload=payload,
        )

        return JSONResponse(status_code=201, content=result.model_dump())

    except HTTPException:
        raise
    except ValueError as exc:
        message = str(exc)
        if "introuvable" in message.lower():
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=422, detail=message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def list_course_sections(
    course_id: int,
    version_id: Optional[int] = None,
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.list_course_sections(
            conn,
            course_id=course_id,
            version_id=version_id,
        )

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except ValueError as exc:
        message = str(exc)
        if "introuvable" in message.lower():
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=422, detail=message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def delete_course(course_id: int):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion db impossible")
        
        result = CourseService.delete_course(
            conn,
            course_id=course_id
        )

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))
    except HTTPException:
        raise
    except ValueError  as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def list_course_tags():
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.list_course_tags(conn)

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def list_source_pages(source_id: int):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.list_source_pages(
            conn,
            source_id=source_id,
        )

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


async def list_source_media(source_id: int):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.list_source_media(
            conn,
            source_id=source_id,
        )

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

async def reprocess_source_content(
    request: Request,
    source_id: int,
    pdf_file: Optional[UploadFile] = File(None),
    slide_mode: Optional[str] = Form(None),
    doc_mode: str = Form("CLASSIC"),
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        parsed_slide_mode = _parse_bool(slide_mode, default=None)

        uploaded_pdf_bytes: Optional[bytes] = None
        uploaded_pdf_filename: Optional[str] = None
        uploaded_pdf_mime_type: Optional[str] = None

        if pdf_file is not None:
            uploaded_pdf_bytes = await pdf_file.read()
            if not uploaded_pdf_bytes:
                raise HTTPException(status_code=400, detail="Fichier PDF vide ou non recu.")
            uploaded_pdf_filename = pdf_file.filename or "document.pdf"
            uploaded_pdf_mime_type = pdf_file.content_type or "application/pdf"

        manual_slide_media = await _extract_manual_slide_media(request)

        result = CourseService.reprocess_source_content(
            conn,
            source_id=source_id,
            uploaded_pdf_bytes=uploaded_pdf_bytes,
            uploaded_pdf_filename=uploaded_pdf_filename,
            uploaded_pdf_mime_type=uploaded_pdf_mime_type,
            forced_slide_mode=parsed_slide_mode,
            requested_doc_mode=doc_mode,
            manual_slide_media=manual_slide_media,
        )

        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
     raise
    except ValueError as exc:
        message = str(exc)
        if (
            "introuvable" in message.lower()
            or "aucun fichier pdf" in message.lower()
            or "pdf stocke" in message.lower()
        ):
            raise HTTPException(status_code=404, detail=message)
        raise HTTPException(status_code=422, detail=message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    
async def create_draft_course(
    request: Request,
    pdf_file: UploadFile = File(...),
    ue_code: str = Form(...),
    code: str = Form(...),
    title: str = Form(...),
    slug: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    description: Optional[str] = Form(None),
    description_short: Optional[str] = Form(None),
    semester_no: Optional[int] = Form(None),
    year_no: Optional[int] = Form(None),
    ects: Optional[float] = Form(None),
    order_no: int = Form(0),
    slide_mode: Optional[str] = Form(None),
    doc_mode: str = Form("CLASSIC"),
    is_active: str = Form("true"),
    version_label: str = Form("v1.0"),
    source_type: str = Form("UPLOAD"),
    source_role: str = Form("PRIMARY"),
    images_policy: str = Form("AUTO"),
    language: Optional[str] = Form("fr"),
    create_sections: str = Form("false"),
    tag_ids: Optional[str] = Form(None),
    new_tags: Optional[str] = Form(None),
    cover_file: Optional[UploadFile] = File(None),
):
    conn = None

    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        pdf_bytes = await pdf_file.read()
        if not pdf_bytes:
            raise HTTPException(status_code=400, detail="Fichier PDF vide ou non recu.")

        cover_bytes = None
        if cover_file is not None:
            cover_bytes = await cover_file.read() or None

        parsed_is_active = _parse_bool(is_active, default=True)
        parsed_create_sections = _parse_bool(create_sections, default=False)
        parsed_slide_mode = _parse_bool(slide_mode, default=None)
        manual_slide_media = await _extract_manual_slide_media(request)

        parsed_tag_ids = []
        if tag_ids:
            parsed_tag_ids = [int(x.strip()) for x in tag_ids.split(",") if x.strip()]

        parsed_new_tags = []
        if new_tags:
            parsed_new_tags = [x.strip() for x in new_tags.split(",") if x.strip()]

        payload = CourseCreatePayload(
            ue_code=ue_code,
            code=code,
            title=title,
            slug=slug,
            description=description,
            description_short=description_short,
            semester_no=semester_no,
            year_no=year_no,
            ects=ects,
            order_no=order_no,
            doc_mode=doc_mode,
            status="DRAFT",
            is_active=parsed_is_active is True,
            version_label=version_label,
            source_type=source_type,
            source_role=source_role,
            images_policy=images_policy,
            language=language,
            create_sections=parsed_create_sections is True,
            tag_ids=parsed_tag_ids,
            new_tags=parsed_new_tags,
        )

        result = CourseService.create_draft_course(
            conn,
            payload=payload,
            created_by=int(current_user["id"]),
            pdf_bytes=pdf_bytes,
            pdf_filename=pdf_file.filename or "document.pdf",
            pdf_mime_type=pdf_file.content_type or "application/pdf",
            cover_bytes=cover_bytes,
            cover_filename=cover_file.filename if cover_file else None,
            cover_mime_type=cover_file.content_type if cover_file else None,
            forced_slide_mode=parsed_slide_mode,
            manual_slide_media=manual_slide_media,
        )

        return JSONResponse(status_code=201, content=result.model_dump())

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            conn.close()


async def list_draft_courses(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: Optional[str] = Query(None),
):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.list_draft_courses(
            conn,
            page=page,
            page_size=page_size,
            q=q,
        )
        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            conn.close()


async def get_draft_course_detail(course_id: int):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.get_draft_course_detail(conn, course_id)
        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            conn.close()


async def publish_draft_course(course_id: int):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = CourseService.publish_draft_course(conn, course_id=course_id)
        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            conn.close()