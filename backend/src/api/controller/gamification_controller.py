from fastapi import Depends, HTTPException, Query
from utils.auth import get_current_user_id
from database.connection import get_db_connection, release_db_connection
from api.services.service_revision.gamification_service import GamificationService

async def gamification_me(uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = GamificationService(conn)
        res = service.get_me(user_id=uid)
        conn.commit()
        return res
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def gamification_leaderboard(
    limit: int = Query(20, ge=1, le=100),
    uid: int = Depends(get_current_user_id),  
):
    conn = get_db_connection()
    try:
        service = GamificationService(conn)
        res = service.leaderboard(limit=limit)
        return res
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)