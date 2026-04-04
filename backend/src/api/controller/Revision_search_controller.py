from __future__ import annotations
from fastapi import HTTPException, Query, Depends
from typing import List, Optional
from  api.services.service_revision.revision_service import RevisionService
from  api.services.service_revision.revision_search_service import RevisionSearchService
from database.connection import get_db_connection, release_db_connection
from utils.auth import get_current_user_id

from schema.revision_schema import SheetTagsUpdateIn

async def search_revision(
    q: str = Query(..., min_length=1, max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    status: Optional[str] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sort: str = Query("rank", max_length=20),
    order: str = Query("desc", max_length=10),
    favorite_only: bool = Query(False),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionSearchService(conn)
        return service.search_revision(
            user_id=uid,
            q=q,
            tags=tags,
            status=status,
            target_type=target_type,
            target_id=target_id,
            limit=limit,
            offset=offset,
            sort=sort,
            order=order,
            favorite_only=favorite_only,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def update_sheet_tags(
    sheet_id: int,
    payload: SheetTagsUpdateIn,
    uid: int = Depends(get_current_user_id),
):
    _ = uid
    conn = get_db_connection()
    try:
        service = RevisionService(conn)
        row = service.update_sheet_tags(sheet_id, payload.tags)
        conn.commit()
        return {"sheet_id": int(row["id"]), "tags": list(row.get("tags") or [])}
    except ValueError as e:
        conn.rollback()
        msg = str(e)
        if "not found" in msg:
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)





async def get_revision_search_scope(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    status: Optional[str] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    top_tags_limit: int = Query(20, ge=1, le=50),
    mode: str = Query("strict", max_length=20),
    favorite_only: bool = Query(False),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionSearchService(conn)
        return service.get_search_scope(
            user_id=uid,
            q=q,
            tags=tags,
            status=status,
            target_type=target_type,
            target_id=target_id,
            top_tags_limit=top_tags_limit,
            mode=mode,
            favorite_only=favorite_only,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def search_revision_grouped(
    q: str = Query(..., min_length=1, max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    status: Optional[str] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    per_sheet_limit: int = Query(3, ge=0, le=10),
    sort: str = Query("rank", max_length=20),
    order: str = Query("desc", max_length=10),
    favorite_only: bool = Query(False),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionSearchService(conn)
        return service.search_revision_grouped(
            user_id=uid,
            q=q,
            tags=tags,
            status=status,
            target_type=target_type,
            target_id=target_id,
            limit=limit,
            offset=offset,
            per_sheet_limit=per_sheet_limit,
            sort=sort,
            order=order,
            favorite_only=favorite_only,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)