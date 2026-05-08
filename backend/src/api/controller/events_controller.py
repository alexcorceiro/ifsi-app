from __future__ import annotations
from fastapi import Depends, HTTPException, Query

from utils.auth import get_current_user_id
from database.connection import get_db_connection, release_db_connection
from api.services.service_revision.events_service import EventsService


async def events_me(
    limit: int = Query(50, ge=1, le=200),
    ui_only: bool = Query(True),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = EventsService(conn)
        return service.my_events(user_id=uid, limit=limit, ui_only=ui_only)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)