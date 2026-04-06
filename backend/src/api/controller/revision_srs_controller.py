from fastapi import HTTPException , Depends
from database.connection import get_db_connection, release_db_connection
from api.services.service_revision.revision_srs_service import RevisionSrsService
from schema.revision_schema import FlashcardCreateIn, FlashcardUpdateIn, SrsReviewIn, SrsInitIn, SrsReviewBulkIn
from utils.auth import get_current_user_id


async def create_flashcard(payload: FlashcardCreateIn):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        flashcard_id = service.create_flashcard(payload.model_dump())
        conn.commit()
        return {"id": flashcard_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def list_flashcards(lesson_id: int | None = None, note_id: int | None = None, tag: str | None = None, limit: int = 50, offset: int = 0):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        items = service.list_flashcards(lesson_id=lesson_id, note_id=note_id, tag=tag, limit=limit, offset=offset)
        return {"items": items, "limit": limit, "offset": offset}
    finally:
        release_db_connection(conn)

async def update_flashcard(flashcard_id: int, payload: FlashcardUpdateIn):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        updated = service.update_flashcard(flashcard_id, payload.model_dump(exclude_none=True))
        conn.commit()
        return updated
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def delete_flashcard(flashcard_id: int):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        ok = service.delete_flashcard(flashcard_id)
        conn.commit()
        return {"ok": ok}
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_due(user_id: int, limit: int = 20):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        return service.due(user_id=user_id, limit=limit)
    finally:
        release_db_connection(conn)

async def srs_review(payload: SrsReviewIn, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        res = service.review(
            user_id=uid,
            flashcard_id=payload.flashcard_id,
            quality=payload.quality,
            meta=payload.meta,
        )
        conn.commit()
        return res
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)
        
async def srs_stats(uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        return service.stats(user_id=uid)
    finally:
        release_db_connection(conn)

async def srs_init(payload: SrsInitIn, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        res = service.init_bulk(
            user_id=uid,
            flashcard_ids=payload.flashcard_ids,
            sheet_id=payload.sheet_id,
            due_now=payload.due_now,
        )
        conn.commit()
        return res
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_review_bulk(payload: SrsReviewBulkIn, uid: int = Depends(get_current_user_id)):
    if not payload.reviews:
        raise HTTPException(status_code=400, detail="reviews ne peut pas être vide")

    # optionnel mais très utile : éviter 2 reviews sur la même carte dans le même batch
    ids = [r.flashcard_id for r in payload.reviews]
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=400, detail="flashcard_id en doublon dans reviews")

    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        reviews = [r.model_dump() for r in payload.reviews]  # Pydantic v2
        res = service.review_bulk(user_id=uid, reviews=reviews)
        conn.commit()
        return res
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        # on renvoie plus propre qu’un “list index out of range”
        raise HTTPException(status_code=500, detail=f"bulk review failed: {str(e)}")
    finally:
        release_db_connection(conn)