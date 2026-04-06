from __future__ import  annotations
from fastapi import HTTPException, Query , Depends
from typing import Optional
from starlette.responses import RedirectResponse

from api.services.service_revision.revision_fav_service import RevisionFavService
from api.services.service_revision.revision_service import RevisionService
from api.services.service_revision.revision_srs_service import RevisionSrsService
from schema.revision_schema import (
    RevisionSheetCreateIn,
    RevisionSheetUpdateIn,
    RevisionSheetItemCreateIn,
    SheetAssetCreateIn,
    ReorderItemsIn,
    SheetItemsBulkIn,
    FlashcardsGenerateIn
)
from api.services.service_revision.revision_search_service import RevisionSearchService
from database.connection import get_db_connection, release_db_connection
from utils.auth import get_current_user_id


async def create_sheet(payload: RevisionSheetCreateIn):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        sheet_id = service.create_sheet(payload.model_dump())
        conn.commit()
        return {"id": sheet_id}
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def list_sheets(
      course_id: int | None = None,
    version_id: int | None = None,
    target_type: str | None = None,
    target_id: int | None = None,
    status: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),   
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        items = service.list_sheets(
            course_id=course_id,
            version_id=version_id,
            target_type=target_type,
            target_id=target_id,
            status=status,
            limit=limit,
            offset=offset,
        )
        return {"items": items, "limit": limit, "offset": offset}
    finally:
        release_db_connection(conn)

async def get_sheet(
    sheet_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        fav_service = RevisionFavService(conn)

        data = service.get_sheet(sheet_id=sheet_id, user_id=uid)

        fav_service.add_sheet_view(user_id=uid, sheet_id=sheet_id)

        conn.commit()
        return data
    except ValueError as e:
        conn.rollback()
        msg = str(e).lower()
        if "not found" in msg or "introuvable" in msg:
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_sheet(
    sheet_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        fav_service = RevisionFavService(conn)

        data = service.get_sheet(sheet_id)

        fav_service.add_sheet_view(user_id=uid, sheet_id=sheet_id)

        conn.commit()
        return data
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_sheet_full(
    sheet_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        fav_service = RevisionFavService(conn)

        data = service.get_sheet_full(sheet_id)

        fav_service.add_sheet_view(user_id=uid, sheet_id=sheet_id)

        conn.commit()
        return data
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def render_sheet(sheet_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        return service.render_sheet_blocks(sheet_id)

    except ValueError as e:
        # not found métier
        raise HTTPException(status_code=404, detail=str(e))

    except Exception as e:
        # erreur technique
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        release_db_connection(conn)

async def update_sheet(sheet_id: int, payload: RevisionSheetUpdateIn):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        updated = service.update_sheet(sheet_id, payload.model_dump(exclude_unset=True))
        conn.commit()
        return updated
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)


async def delete_sheet(sheet_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        service.delete_sheet(sheet_id)
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        # si not found => 404
        msg = str(e)
        if "not found" in msg:
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    finally:
        release_db_connection(conn)

async def add_item(payload: RevisionSheetItemCreateIn):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        item_id = service.add_item(payload.model_dump())
        conn.commit()
        return {"id": item_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)


async def list_items(sheet_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        items = service.list_items(sheet_id)
        return {"items": items}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        release_db_connection(conn)


async def delete_item(item_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        service.delete_item(item_id)
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        msg = str(e)
        if "not found" in msg:
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    finally:
        release_db_connection(conn)

async def add_asset(payload: SheetAssetCreateIn):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        asset_id = service.add_asset(payload.model_dump())
        conn.commit()
        return {"id": asset_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)


async def list_assets(sheet_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        assets = service.list_assets(sheet_id)
        return {"items": assets}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        release_db_connection(conn)


async def delete_asset(asset_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        service.delete_asset(asset_id)
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        msg = str(e)
        if "not found" in msg:
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    finally:
        release_db_connection(conn)


async def render_sheet_pages(sheet_id: int):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        return service.render_sheet_pages(sheet_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def reorder_sheet_items(sheet_id: int, payload: ReorderItemsIn):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        res = service.reorder_items(sheet_id, [m.model_dump() for m in payload.moves])
        conn.commit()
        return res
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def bulk_update_sheet_items(sheet_id: int, payload: SheetItemsBulkIn):
    conn = get_db_connection()
    try:
        conn = get_db_connection()
        service = RevisionService(conn)
        updates = [u.model_dump(exclude_none=True) for u in payload.updates]
        res = service.bulk_update_items(sheet_id, updates)
        conn.commit()
        return res
    except ValueError as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            release_db_connection(conn)

async def publish_sheet(
    sheet_id: int,
    due_now: bool = Query(True),
    redirect: bool = Query(False),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        result = service.publish(
            user_id=uid,
            sheet_id=sheet_id,
            due_now=due_now,
            meta={"source": "sheet_publish"},
        )
        conn.commit()

        if redirect:
            return RedirectResponse(url=result["next_url"], status_code=303)

        return result
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def generate_flashcards(payload: FlashcardsGenerateIn):
    conn = get_db_connection()
    try:
        conn = get_db_connection()
        service = RevisionService(conn)
        res = service.generate_flashcards_from_sheet(
            sheet_id=payload.sheet_id,
            dry_run=payload.dry_run,
            tags=payload.tags,
        )
        if not payload.dry_run:
            conn.commit()
        return res
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            release_db_connection(conn)

async def list_generated_flashcards(sheet_id: int, limit: int = 50, offset: int = 0):
        conn = get_db_connection()
        try:
            
            service = RevisionService(conn)
            return service.list_generated_flashcards(sheet_id=sheet_id, limit=limit, offset=offset)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if conn:
                release_db_connection(conn)

async def purge_flashcards(sheet_id: int):
    conn = None
    try:
        conn = get_db_connection()
        service = RevisionService(conn)
        res = service.purge_flashcards_for_sheet(sheet_id)
        conn.commit()
        return res
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            release_db_connection(conn)

async def regenerate_flashcards(payload: FlashcardsGenerateIn):
    conn = None
    try:
        conn = get_db_connection()
        service = RevisionService(conn)

        purge = service.purge_flashcards_for_sheet(payload.sheet_id)

        generate = service.generate_flashcards_from_sheet(
            sheet_id=payload.sheet_id,
            dry_run=False,
            tags=payload.tags,
        )

        conn.commit()
        return {"purge": purge, "generate": generate}
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            release_db_connection(conn)

async def flashcards_due_me(limit: int = 20, reveal: bool = False, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        return service.due_full(user_id=uid, limit=limit, reveal=reveal)
    finally:
        release_db_connection(conn)

async def get_flashcard_by_id(flashcard_id: int, reveal: bool = False, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = RevisionSrsService(conn)
        return service.get_flashcard_for_user(user_id=uid, flashcard_id=flashcard_id, reveal=reveal)
    finally:
        release_db_connection(conn)


async def add_favorite(sheet_id: int, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        res = service.favorite_add(uid, sheet_id)
        conn.commit()
        return res
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def remove_favorite(
    sheet_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)

        result = service.favorite_remove(
            user_id=uid,
            sheet_id=sheet_id
        )

        conn.commit()
        return result

    except ValueError as e:
        conn.rollback()
        if "not found" in str(e):
            raise HTTPException(status_code=404, detail="sheet introuvable")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        release_db_connection(conn)

async def list_favorites(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sort: str = Query("created_at", max_length=20),
    order: str = Query("desc", max_length=10),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        return service.favorites_list(uid, limit, offset, sort, order)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_favorites_scope(
    top_tags_limit: int = Query(20, ge=1, le=50),
    mode: str = Query("strict", max_length=20),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionSearchService(conn)
        return service.get_favorites_scope(user_id=uid, top_tags_limit=top_tags_limit, mode=mode)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)