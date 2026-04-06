from fastapi import Depends, HTTPException, Query
from utils.auth import get_current_user_id
from database.connection import get_db_connection, release_db_connection
from api.services.service_revision.srs_progress_service import SrsProgressService
from datetime import datetime, timezone

def _now_utc():
    return datetime.now(timezone.utc)

async def srs_today(
    goal: int = Query(20, ge=1, le=200),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = SrsProgressService(conn)
        return service.today(user_id=uid, goal=goal, now_utc=_now_utc())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)