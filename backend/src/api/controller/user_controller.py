from database.connection import get_db_connection, release_db_connection
from typing import Optional, Tuple, List, Dict, Any
from fastapi import HTTPException
from api.services.user_service import UserService

async def get_user(user_id: int, include_acl: bool = False):
    conn = get_db_connection()
    try:
        service = UserService(conn)
        return service.get_user_by_id(user_id, include_acl=include_acl)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)

async def list_user(limit: int = 100, offset: int = 0):
    conn = get_db_connection()
    try:
        service = UserService(conn)
        return service.list_users(limit=limit,  offset=offset)
    finally:
        release_db_connection(conn)


def get_roles_by_user_id(user_id: int) -> List[str]:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT DISTINCT r.code
            FROM user_roles ur
            JOIN roles r ON r.id = ur.role_id
            WHERE ur.user_id = %s;
        """, (user_id,))
        rows = cur.fetchall() or []
        return [r[0] for r in rows]
    finally:
        cur.close()
        conn.close()


def get_permissions_by_user_id(user_id: int) -> List[str]:
 
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT DISTINCT p.code
            FROM user_roles ur
            JOIN role_permissions rp ON rp.role_id = ur.role_id
            JOIN permissions p       ON p.id = rp.permission_id
            WHERE ur.user_id = %s;
            """,
            (user_id,),
        )
        rows = cur.fetchall() or []
        return [r[0] for r in rows]
    finally:
        cur.close()
        conn.close()

async def update_user(user_id: int, first_name: str, last_name: str):
    conn = get_db_connection()
    try:
        service = UserService(conn)
        res = service.update_user(user_id, first_name, last_name)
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


async def set_user_active(user_id: int, is_active: bool):
    conn = get_db_connection()
    try:
        service = UserService(conn)
        res = service.set_active(user_id, is_active=is_active)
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


async def delete_user(user_id: int):
    conn = get_db_connection()
    try:
        service = UserService(conn)
        res = service.delete_user(user_id)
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


        