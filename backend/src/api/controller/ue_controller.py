from typing import Optional
from fastapi import HTTPException, Query
from fastapi.responses import JSONResponse

from database.connection import get_db_connection
from schema.ue_schema import UECreatePayload, UEUpdatePayload
from api.services.service_ue.ue_service import UeService

async def create_ue(payload: UECreatePayload):
    conn= None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="connexion db impossible")
        
        result = UeService.create_ue(conn, payload)
        return JSONResponse(status_code=201, content=result.model_dump())
    except Exception:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            conn.close()

async def list_ues(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: Optional[str] = Query(None),
    program_id: Optional[int] = Query(None, ge=1),
    year_no: Optional[int] = Query(None, ge=1, le=3),
    semester_no: Optional[int] = Query(None, ge=1, le=6),
    is_active: Optional[bool] = Query(None),
):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = UeService.list_ues(
            conn,
            page=page,
            page_size=page_size,
            q=q,
            program_id=program_id,
            year_no=year_no,
            semester_no=semester_no,
            is_active=is_active,
        )
        return JSONResponse(status_code=200, content=result.model_dump(mode="json"))

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(exc)}")
    finally:
        if conn is not None:
            conn.close()


async def get_ue_detail(ue_id: int):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = UeService.get_ue_detail(conn, ue_id)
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


async def update_ue(ue_id: int, payload: UEUpdatePayload):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = UeService.update_ue(conn, ue_id, payload)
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


async def delete_ue(ue_id: int):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            raise HTTPException(status_code=500, detail="Connexion DB impossible.")

        result = UeService.delete_ue(conn, ue_id)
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