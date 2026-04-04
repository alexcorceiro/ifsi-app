# -*- coding: utf-8 -*-
from datetime import datetime
from typing import Optional, Tuple , Dict, Any
from fastapi import HTTPException
from database.connection import get_db_connection , release_db_connection
from schema.auth import RegisterIn, LoginIn, LogoutOut , RefreshIn
from api.services.auth_service import AuthService

async def register(payload: RegisterIn):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        user = service.register(payload)
        conn.commit()
        return user
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)

async def login(payload: LoginIn):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        res = service.login(payload)
        conn.commit()
        return res
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally: 
        release_db_connection(conn)

async def refresh(payload: RefreshIn):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        res = service.refresh_access_token(payload.refresh_token)
        conn.commit()
        return res
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=401, detail=str(e))
    finally:
        release_db_connection(conn)

async def logout(payload: RefreshIn):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        res = service.logout(payload.refresh_token)
        conn.commit()
        return res
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally: 
        release_db_connection(conn)

async def logout_all(payload: RefreshIn):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        res = service.logout_all(payload.refresh_token)
        conn.commit()
        return res
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
         conn.rollback()
         raise HTTPException(status_code=401, detail=str(e))
    finally:
        release_db_connection(conn)

async def me (access_token: str):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        return service.me_from_access_token(access_token)
    except HTTPException:
        raise
    except Exception as e :
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)



def add_session(user_id: int, token_hash: str, expires_at: datetime) -> int:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO public.sessions (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s)
            RETURNING id;
        """, (user_id, token_hash, expires_at))
        sid = cur.fetchone()[0]
        conn.commit()
        return sid
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

def get_session_by_token_hash(token_hash: str) -> dict | None:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
              SELECT id, user_id, token_hashn, expires_at, created_at
                    FROM sessions
              WHERE token_hash = %s
                    AND (expires_at IS NULL OR expires_at > NOW() )
              LIMIT 1;
        """, (token_hash,))
        row = cur.fetchone()
        if not row:
            return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))
    finally:
        cur.close()
        conn.close()

def get_active_session_by_user_id(user_id: int) -> dict | None:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT id, user_id, token_hash, created_at, expires_at
                    FROM sessions WHERE user_id= %s
                    AND (expires_at IS NULL OR expires_at > NOW())
                    ORDER BY created_at DESC LIMIT 1;
        """,(user_id))
        row = cur.fetchone()
        if not row:
            return None
        clos = [d[0] for d in cur.description]
        return dict(zip(clos, row))
    finally:
        cur.close()
        conn.close()


def get_session_by_token_hash(token_hash: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT id, user_id, token_hash, created_at, expires_at
                    FROM public.sessions
                    WHERE token_hash = %s
                    AND (expires_at, IS NULL OR expires_at > NOW())
                    LIMIT 1;
        """,(token_hash))
        row = cur.fetchone()
        if not row:
            return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))
    finally:
        cur.close()
        conn.close()

async def get_user_connected(access_token: str):
    conn = get_db_connection()
    try:
        service = AuthService(conn)
        return service.get_user_connected(access_token)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        release_db_connection(conn)


def has_any_active_session(user_id: int) -> bool:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT 1
            FROM public.sessions
            WHERE user_id = %s
              AND (expires_at IS NULL OR expires_at > NOW())
            LIMIT 1
        """, (user_id,))
        return cur.fetchone() is not None
    finally:
        cur.close()
        conn.close()


def fetch_me_if_session_active(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT
              u.id, u.email, u.first_name, u.last_name, u.pseudo,
              u.is_active, u.created_at
            FROM public.users u
            WHERE u.id = %s
              AND u.is_active = TRUE
              AND EXISTS (
                  SELECT 1
                  FROM public.sessions s
                  WHERE s.user_id = u.id
                    AND (s.expires_at IS NULL OR s.expires_at > NOW())
                  LIMIT 1
              )
            LIMIT 1;
        """, (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))
    finally:
        cur.close()
        conn.close()



def delete_session_by_token(token_hash: str) -> None:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM sessions WHERE token_hash = %s;", (token_hash,))
        conn.commit()
    finally:
        cur.close()
        from database.connection import release_db_connection
        release_db_connection(conn)



def delete_all_sessions_for_user(user_id: int) -> None:
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM public.sessions WHERE user_id = %s;", (user_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()