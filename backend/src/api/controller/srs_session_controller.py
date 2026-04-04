from __future__ import annotations
from fastapi import Depends, HTTPException, Query
from uuid import UUID

from utils.auth import get_current_user_id
from database.connection import get_db_connection, release_db_connection
from  api.services.service_revision.srs_session_service import SrsSessionService
from schema.revision_schema import SessionStartIn, SessionRevealIn, SessionAnswerIn, SessionCompleteIn
from api.services.service_revision.srs_session_summary_service import SrsSessionSummaryService
from api.services.service_revision.srs_session_complete_service import SrsSessionCompleteService

async def srs_session_start(body: SessionStartIn, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        res = service.start(user_id=uid, limit=body.limit, meta=body.meta, force_new=body.force_new)
        conn.commit()
        return res
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def srs_session_reveal(session_id: UUID, body: SessionRevealIn, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        res = service.reveal(
            user_id=uid,
            session_id=session_id,
            flashcard_id=body.flashcard_id,
            position=body.position,
            meta=body.meta,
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


async def srs_session_answer(session_id: UUID, body: SessionAnswerIn, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        res = service.answer(
            user_id=uid,
            session_id=session_id,
            flashcard_id=body.flashcard_id,
            position=body.position,
            quality=body.quality,
            meta=body.meta,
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


async def srs_session_abort(session_id: UUID, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        Service = SrsSessionService(conn)
        res = Service.abort(user_id=uid, session_id=session_id)
        conn.commit()
        return res
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_session_get(session_id: UUID, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        return service.get(user_id=uid, session_id=session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_sessions_history(limit: int = Query(20, ge=1, le=100), uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        return service.history(user_id=uid, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_session_resume(session_id: UUID, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        res = service.resume(user_id=uid, session_id=session_id)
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

async def srs_session_active(uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionService(conn)
        return service.active(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_session_summary(session_id: UUID, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = SrsSessionSummaryService(conn)
        return service.get_summary(user_id=uid, session_id=session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def srs_session_complete(
    session_id: UUID,
    body: SessionCompleteIn,
    goal: int = Query(20, ge=1, le=200),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = SrsSessionCompleteService(conn)
        res = service.complete(user_id=uid, session_id=session_id, meta=body.meta, goal=goal)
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