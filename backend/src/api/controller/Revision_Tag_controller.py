from __future__ import  annotations
from fastapi import HTTPException, Query , Depends
from typing import Optional
from starlette.responses import RedirectResponse
from utils.auth import get_current_user_id
from database.connection import get_db_connection, release_db_connection

from api.services.service_revision.Tag_service import (TagService )
from schema.Tags_Schema import ( 
    RenameTagIn, MergeTagsIn , RemoveTagIn
)

async def list_tags(
    q: str = Query("", max_length=60),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    favorite_only: bool = Query(False),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = TagService(conn)
        return service.list_tags(
            user_id=uid,
            q=q,
            limit=limit,
            offset=offset,
            favorite_only=favorite_only,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_tags_stats(
    favorite_only: bool = Query(False),
    top_limit: int = Query(10, ge=1, le=50),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = TagService(conn)
        return service.get_tags_stats(
            user_id=uid,
            favorite_only=favorite_only,
            top_limit=top_limit,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def rename_tag(
    payload: RenameTagIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = TagService(conn)
        result = service.rename_tag(old_tag=payload.old_tag, new_tag=payload.new_tag)
        conn.commit()
        return result
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def merge_tags(
    payload: MergeTagsIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = TagService(conn)
        result = service.merge_tags(source_tag=payload.source_tag, target_tag=payload.target_tag)
        conn.commit()
        return result
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def suggest_tags(
    q: str = Query("", max_length=60),
    limit: int = Query(10, ge=1, le=50),
    favorite_only: bool = Query(False),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = TagService(conn)
        return service.suggest_tags(
            user_id=uid,
            q=q,
            limit=limit,
            favorite_only=favorite_only,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def remove_tag(
    payload: RemoveTagIn,
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = TagService(conn)
        result = service.remove_tag(tag=payload.tag)
        conn.commit()
        return result
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)