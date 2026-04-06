from __future__ import annotations
from typing import Any, Dict, Optional, List
from psycopg2.extras import Json


def _fetchone_dict(cur) -> Optional[Dict[str, Any]]:
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    cols = [d.name if hasattr(d, 'name') else d[0] for d in cur.description ]
    return dict(zip(cols, row))

def _row_id(row) -> int:
    if row is None:
        raise ValueError("RETURNING id vide")
    return int(row["is"]) if isinstance(row, dict) else int(row[0])

class AuthRepo:
    @staticmethod
    def get_user_by_email(cur, email: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, email, password_hash, first_name, last_name, pseudo, is_active, created_at
            FROM auth.users
            WHERE email=%s
            LIMIT 1
            """,
            (email,),
        )
        return _fetchone_dict(cur)
    
    @staticmethod
    def insert_user(cur, data: Dict[str, Any]) -> Dict[str, Any]:
        cur.execute(
            """
            INSERT INTO auth.users (
              email, password_hash, first_name, last_name, pseudo,
              phone_number, address_line1, address_line2, postal_code,
              city, country, date_of_birth
            )
            VALUES (
              %(email)s, %(password_hash)s, %(first_name)s, %(last_name)s, %(pseudo)s,
              %(phone_number)s, %(address_line1)s, %(address_line2)s, %(postal_code)s,
              %(city)s, %(country)s, %(date_of_birth)s
            )
            RETURNING id, email, first_name, last_name, pseudo, is_active, created_at
            """,
            data,
        )
        row = _fetchone_dict(cur)
        if not row:
            raise ValueError("insert_user: aucune ligne retournée")
        return row

    @staticmethod
    def add_session(cur, user_id: int, token_hash: str, expires_at) -> int:
        cur.execute(
            """
            INSERT INTO auth.sessions (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (user_id, token_hash, expires_at),
        )
        return _row_id(cur.fetchone())

    @staticmethod
    def get_session_by_token_hash(cur, token_hash: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, user_id, token_hash, created_at, expires_at
            FROM auth.sessions
            WHERE token_hash=%s
              AND (expires_at IS NULL OR expires_at > NOW())
            LIMIT 1
            """,
            (token_hash,),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def delete_session_by_token_hash(cur, token_hash: str) -> bool:
        cur.execute(
            "DELETE FROM auth.sessions WHERE token_hash=%s RETURNING id",
            (token_hash,),
        )
        return cur.fetchone() is not None

    @staticmethod
    def delete_all_sessions_for_user(cur, user_id: int) -> int:
        cur.execute(
            "DELETE FROM auth.sessions WHERE user_id=%s RETURNING id",
            (user_id,),
        )
        rows = cur.fetchall()
        return len(rows) if rows else 0

    @staticmethod
    def has_any_active_session(cur, user_id: int) -> bool:
        cur.execute(
            """
            SELECT 1
            FROM auth.sessions
            WHERE user_id=%s AND (expires_at IS NULL OR expires_at > NOW())
            LIMIT 1
            """,
            (user_id,),
        )
        return cur.fetchone() is not None

    @staticmethod
    def fetch_me_if_session_active(cur, user_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT u.id, u.email, u.first_name, u.last_name, u.pseudo, u.is_active, u.created_at
            FROM auth.users u
            WHERE u.id=%s
              AND u.is_active=TRUE
              AND EXISTS (
                SELECT 1 FROM auth.sessions s
                WHERE s.user_id=u.id AND (s.expires_at IS NULL OR s.expires_at > NOW())
                LIMIT 1
              )
            LIMIT 1
            """,
            (user_id,),
        )
        return _fetchone_dict(cur)
    
    @staticmethod
    def get_active_session_by_user_id(cur, user_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, user_id, token_hash, created_at, expires_at
            FROM auth.sessions
            WHERE user_id=%s
              AND (expires_at IS NULL OR expires_at > NOW())
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (user_id,),
        )
        return _fetchone_dict(cur)
    
    @staticmethod
    def get_user_roles(cur, user_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT r.id, r.label, r.description
            FROM auth.user_roles ur
            JOIN auth.roles r ON r.id = ur.role_id
            WHERE ur.user_id = %s
            ORDER BY r.label ASC
            """,
            (user_id,),
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "label": row[1],
                "description": row[2],
            }
            for row in rows
        ]
    
    @staticmethod
    def get_user_permissions(cur, user_id: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT DISTINCT p.id, p.code, p.description
            FROM auth.user_roles ur
            JOIN auth.role_permissions rp ON rp.role_id = ur.role_id
            JOIN auth.permissions p ON p.id = rp.permission_id
            WHERE ur.user_id = %s
            ORDER BY p.code ASC
            """,
            (user_id,),
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "code": row[1],
                "description": row[2],
            }
            for row in rows
        ]