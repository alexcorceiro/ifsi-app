from typing import Dict, List, Optional, Any , Iterable
from api.controller import user_controller
from __future__ import annotations
from core.user_repo import UserRepo



class UserService:
    def __init__(self, conn):
        self.conn = conn

    def get_user_by_id(self, user_id: int, include_acl: bool = False) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            user = UserRepo.get_user_by_id(cur, user_id)
            if not user : 
                raise ValueError("Utilisateur introuvable")

            if include_acl:
               user["roles"] = UserRepo.get_role_codes_by_user_id(cur, user_id)
               user["permissions"] = UserRepo.get_permission_codes_by_user_id(cur, user_id)

            return user        
        

    def list_users(self, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        limit = max(1, min(int(limit), 500))
        offset = max(0, int(offset))
        with self.conn.cursor() as cur:
            items = UserRepo.list_users(cur, limit, offset)
            return {"items": items, "limit": limit, "offset": offset}
        
    
    def has_any_role(self, user_id: int, roles: List[str]) -> bool:
        if not roles:
            return True
        with self.conn.cursor() as cur:
            user_roles = set(UserRepo.get_role_codes_by_user_id(cur, user_id))
        return any(r in user_roles for r in roles)

    def has_permissions(self, user_id: int, required: List[str]) -> bool:
        if not required:
            return True
        with self.conn.cursor() as cur:
            perms = set(UserRepo.get_permission_codes_by_user_id(cur, user_id))
        return all(p in perms for p in required)

    def has_all_roles(user_id: int, required_roles: List[str]) -> bool:
        if not required_roles:
            return True
        user_roles = set(user_controller.get_roles_by_user_id(user_id) or [])
        return set(required_roles).issubset(user_roles)

    
    def update_user(self, user_id: int, first_name: str, last_name: str) -> Dict[str, Any]:
        if first_name is None or last_name is None:
            raise ValueError("first_name et last_name sont requis")
        if len(first_name) > 100 or len(last_name) > 100:
            raise ValueError("Champs trop longs (max 100)")

        with self.conn.cursor() as cur:
            updated = UserRepo.update_user_basic(cur, user_id, first_name, last_name)
            if not updated:
                raise ValueError("Utilisateur introuvable")
            return {"message": "Utilisateur mis à jour", "user": updated}

    def set_active(self, user_id: int, is_active: bool) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            updated = UserRepo.set_user_active(cur, user_id, bool(is_active))
            if not updated:
                raise ValueError("Utilisateur introuvable")
            return {"message": "Statut mis à jour", "user": updated}

    def delete_user(self, user_id: int) -> Dict[str, str]:
        with self.conn.cursor() as cur:
            ok = UserRepo.delete_user(cur, user_id)
            if not ok:
                raise ValueError("Utilisateur introuvable")
        return {"message": "Utilisateur supprimé"}