from __future__ import annotations
from typing import Any, Dict, List, Optional

def _fetchone_dict(cur) -> Optional[Dict[str, Any]]:
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return dict(zip(cols, row))


def _fetchall_dict(cur) -> List[Dict[str, Any]]:
    rows = cur.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]


def _fetchall_first_col(cur) -> List[Any]:
    rows = cur.fetchall()
    return [r[0] for r in rows] if rows else []

class UserRepo:
    @staticmethod
    def get_user_by_id(cur, user_id: int) -> Optional[Dict[str, Any]]:
        cur.execute("""
            SELECT * from public.users WHERE id=%s
            """,(user_id,),)
        return _fetchone_dict(cur)
    
    @staticmethod
    def get_user_by_email(cur, email: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
              id, email, password_hash, first_name, last_name, pseudo,
              phone_number, city, country, is_active, created_at, updated_at
            FROM public.users
            WHERE email=%s
            LIMIT 1
            """,
            (email,),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def list_users(cur, limit: int, offset: int) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
              id, email, first_name, last_name, pseudo, phone_number,
              city, country, is_active, created_at, updated_at
            FROM public.users
            ORDER BY created_at DESC, id DESC
            LIMIT %s OFFSET %s
            """,
            (limit, offset),
        )
        return _fetchall_dict(cur)

    # --- ACL (roles / perms) ---

    @staticmethod
    def get_role_codes_by_user_id(cur, user_id: int) -> List[str]:
        cur.execute(
            """
            SELECT r.code
            FROM public.user_roles ur
            JOIN public.roles r ON r.id = ur.role_id
            WHERE ur.user_id=%s
            ORDER BY r.code
            """,
            (user_id,),
        )
        return _fetchall_first_col(cur)

    @staticmethod
    def get_permission_codes_by_user_id(cur, user_id: int) -> List[str]:
        cur.execute(
            """
            SELECT DISTINCT p.code
            FROM public.user_roles ur
            JOIN public.role_permissions rp ON rp.role_id = ur.role_id
            JOIN public.permissions p ON p.id = rp.permission_id
            WHERE ur.user_id=%s
            ORDER BY p.code
            """,
            (user_id,),
        )
        return _fetchall_first_col(cur)

    # --- Updates ---

    @staticmethod
    def update_user_basic(cur, user_id: int, first_name: str, last_name: str) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            UPDATE public.users
            SET first_name=%s, last_name=%s
            WHERE id=%s
            RETURNING
              id, email, first_name, last_name, pseudo, phone_number,
              city, country, is_active, created_at, updated_at
            """,
            (first_name, last_name, user_id),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def set_user_active(cur, user_id: int, is_active: bool) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            UPDATE public.users
            SET is_active=%s
            WHERE id=%s
            RETURNING
              id, email, first_name, last_name, pseudo, phone_number,
              city, country, is_active, created_at, updated_at
            """,
            (is_active, user_id),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def delete_user(cur, user_id: int) -> bool:
        cur.execute("DELETE FROM public.users WHERE id=%s RETURNING id", (user_id,))
        return cur.fetchone() is not None
    
    @staticmethod
    def get_role_codes_by_user_id(cur, user_id: int) -> List[str]:
        cur.execute(
            """
            SELECT r.code
            FROM public.user_roles ur
            JOIN public.roles r ON r.id = ur.role_id
            WHERE ur.user_id=%s
            ORDER BY r.code
            """,
            (user_id,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows] if rows else []
