from __future__ import annotations
from fastapi import Depends, HTTPException, Query
from typing import List, Optional

from api.services.service_revision.revision_fav_service import RevisionFavService
from api.services.service_revision.revision_collection import RevisionColService

from database.connection import get_db_connection, release_db_connection
from utils.auth import get_current_user_id
from schema.revision_library import LibraryPreferencesIn, SavedLibraryViewIn, SavedLibraryViewPatchIn
from schema.revision_collection import CollectionIn, CollectionItemAddIn, CollectionPatchIn

async def get_library_favorites(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    sort: str = Query("created_at"),
    order: str = Query("desc"),
    limit: int = Query(20),
    offset: int = Query(0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)

        return service.library_favorites(
            user_id=uid,
            q=q,
            tags=tags,
            sort=sort,
            order=order,
            limit=limit,
            offset=offset,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        release_db_connection(conn)


async def get_library_overview(
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()

    try:
        service = RevisionFavService(conn)

        return service.library_overview(
            user_id=uid
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        release_db_connection(conn)
async def get_library_published(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    sort: str = Query("published_at", max_length=20),
    order: str = Query("desc", max_length=10),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        return service.library_published(
            user_id=uid,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            limit=limit,
            offset=offset,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def mark_sheet_viewed(
    sheet_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        data = service.add_sheet_view(user_id=uid, sheet_id=sheet_id)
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

async def get_library_recent(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    sort: str = Query("viewed_at", max_length=20),
    order: str = Query("desc", max_length=10),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        return service.library_recent(
            user_id=uid,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            limit=limit,
            offset=offset,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_library_preferences(
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        return service.get_library_preferences(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def put_library_preferences(
    payload: LibraryPreferencesIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        data = service.update_library_preferences(
            user_id=uid,
            default_sort=payload.default_sort,
            default_order=payload.default_order,
            default_view_mode=payload.default_view_mode,
            last_filters=payload.last_filters,
        )
        conn.commit()
        return data
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def create_saved_library_view(
        payload: SavedLibraryViewIn,
        uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        data = service.create_saved_library_view(
            user_id=uid,
            name=payload.name,
            scope=payload.scope,
            filters_json=payload.filters_json,
            sort=payload.sort,
            order_dir=payload.order_dir,
            view_mode=payload.view_mode,
        )
        conn.commit()
        return data
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def list_saved_library_views(
    uid: int = Depends(get_current_user_id),
    ):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        return service.list_saved_library_views(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_saved_library_view(
    view_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        return service.get_saved_library_view(user_id=uid, view_id=view_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def patch_saved_library_view(
    view_id: int,
    payload: SavedLibraryViewPatchIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        data = service.patch_saved_library_view(
            user_id=uid,
            view_id=view_id,
            payload=payload.model_dump(exclude_unset=True),
        )
        conn.commit()
        return data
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


async def delete_saved_library_view(
    view_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        data = service.delete_saved_library_view(user_id=uid, view_id=view_id)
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


async def create_collection(
    payload: CollectionIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        res = service.create_collection(
            user_id=uid,
            name=payload.name,
            description=payload.description,
            collection_type=payload.collection_type,
            goal=payload.goal,
            session_label=payload.session_label,
            exam_date=payload.exam_date,
            priority=payload.priority,
            estimated_duration_minutes=payload.estimated_duration_minutes,
        )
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


async def list_collection(
    include_archived: bool = Query(False),
    collection_type: Optional[str] = Query(default=None),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        return service.list_collections(
            user_id=uid,
            include_archived=include_archived,
            collection_type=collection_type,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_collection_overview(
    collection_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        return service.get_collection_overview(
            user_id=uid,
            collection_id=collection_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_collection(
        collection_id: int,
        uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        return service.get_collection(
            user_id=uid,
            collection_id=collection_id
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally: 
        release_db_connection(conn) 

async def patch_collection(
    collection_id: int,
    payload: CollectionPatchIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        data = service.patch_collection(
            user_id=uid,
            collection_id=collection_id,
            payload=payload.model_dump(exclude_unset=True),
        )
        conn.commit()
        return data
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


async def duplicate_collection(
    collection_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        data = service.duplicate_collection(
            user_id=uid,
            collection_id=collection_id,
        )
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

async def delete_collection(
    collection_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        data = service.delete_collection(
            user_id=uid,
            collection_id=collection_id,
        )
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


async def add_collection_item(
    collection_id: int,
    payload: CollectionItemAddIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        data = service.add_collection_item(
            user_id=uid,
            collection_id=collection_id,
            sheet_id=payload.sheet_id,
            position=payload.position or 0,
        )
        conn.commit()
        return data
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


async def remove_collection_item(
    collection_id: int,
    sheet_id: int,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        data = service.remove_collection_item(
            user_id=uid,
            collection_id=collection_id,
            sheet_id=sheet_id,
        )
        conn.commit()
        return data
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

async def get_library_favorites_grouped(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    sort: str = Query("created_at", max_length=20),
    order: str = Query("desc", max_length=10),
    group_by: str = Query("target", max_length=20),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        return service.library_favorites_grouped(
            user_id=uid,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            group_by=group_by,
            limit=limit,
            offset=offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_library_published_grouped(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    sort: str = Query("published_at", max_length=20),
    order: str = Query("desc", max_length=10),
    group_by: str = Query("target", max_length=20),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        return service.library_published_grouped(
            user_id=uid,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            group_by=group_by,
            limit=limit,
            offset=offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_library_recent_grouped(
    q: str = Query("", max_length=200),
    tags: Optional[List[str]] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[int] = Query(default=None),
    sort: str = Query("viewed_at", max_length=20),
    order: str = Query("desc", max_length=10),
    group_by: str = Query("target", max_length=20),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionColService(conn)
        return service.library_recent_grouped(
            user_id=uid,
            q=q,
            tags=tags,
            target_type=target_type,
            target_id=target_id,
            sort=sort,
            order=order,
            group_by=group_by,
            limit=limit,
            offset=offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)
    
async def get_recently_viewed_related(
    sheet_id: int,
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = RevisionFavService(conn)
        return service.related_recently_viewed(
            user_id=uid,
            sheet_id=sheet_id,
            limit=limit,
            offset=offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


