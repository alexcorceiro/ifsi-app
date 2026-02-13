# -*- coding: utf-8 -*-
from typing import Optional, List, Any, Dict
from fastapi import Header, HTTPException
from utils.jwt import verify_access_token
from api.services import user_service
from api.services.auth_service import au
from database.connection import get_db_connection, release_db_connection
from core.auth_repo import  AuthRepo
from api.services.user_service import UserService

def require_bearer(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token manquant")
    token = authorization.split(" ", 1)[1].strip()
    payload = verify_access_token(token)
    if not payload or "user_id" not in payload:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")
    return payload


def extract_bearer(authorization: Optional[str]) -> str:
    if not authorization or not isinstance(authorization, str):
        raise HTTPException(status_code=401, detail="Authorization manquant")
    parts = authorization.split(" ", 1)
    print(f"%{parts}")
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Format Bearer invalide")
    return parts[1]

def require_permissions(perms: List[str]):
    def _dep(authorization: Optional[str] = Header(default=None)) -> int:
        payload = require_bearer(authorization)
        uid = int(payload["user_id"])
        if not user_service.has_permissions(uid, perms):
            raise HTTPException(status_code=403, detail=f"Acces refuse (permission): {perms}")
        return uid
    return _dep


def require_any_role(roles: List[str]):
   
    def _dep(authorization: Optional[str] = Header(default=None)) -> int:
        payload = require_bearer(authorization)
        uid = int(payload["user_id"])
        if not user_service.has_any_role(uid, roles):
            raise HTTPException(status_code=403, detail=f"Acces refuse (role): {roles}")
        return uid
    return _dep


# Alias pour compatibilité avec les anciens imports
require_roles = require_any_role


def require_perms_and_roles(perms: List[str] = None, roles: List[str] = None):
  
    perms = perms or []
    roles = roles or []

    def _dep(authorization: Optional[str] = Header(default=None)) -> int:
        payload = require_bearer(authorization)
        uid = int(payload["user_id"])
        if perms and not user_service.has_permissions(uid, perms):
            raise HTTPException(status_code=403, detail=f"Acces refuse (permission): {perms}")
        if roles and not user_service.has_any_role(uid, roles):
            raise HTTPException(status_code=403, detail=f"Acces refuse (role): {roles}")
        return uid

    return _dep


def require_bearer_payload(authorization: Optional[str]) -> Dict[str, Any]:
    token = extract_bearer(authorization)
    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")

    uid = payload.get("user_id") or payload.get("userId")
    if uid is None:
        raise HTTPException(status_code=401, detail="Token incomplet (user_id)")
    payload["user_id"] = int(uid)
    return payload

def get_current_user_id(authorization: Optional[str] = Header(default=None)) -> int:
    payload = require_bearer_payload(authorization)
    return int(payload["user_id"])

def get_current_user(
    authorization: Optional[str] = Header(default=None),
    include_acl: bool = False,
) -> Dict[str, Any]:
    payload = require_bearer_payload(authorization)
    uid = int(payload["user_id"])

    conn = get_db_connection()
    try:
        # 1) Vérifier qu'il existe au moins une session active (logout = supprime session)
        with conn.cursor() as cur:
            if not AuthRepo.has_any_active_session(cur, uid):
                raise HTTPException(status_code=401, detail="Session expirée ou déconnectée")

        # 2) Récupérer user
        service = UserService(conn)
        user = service.get_user_by_id(uid, include_acl=include_acl)

        if user.get("is_active") is False:
            raise HTTPException(status_code=403, detail="Utilisateur désactivé")

        # (optionnel) utile pour debug
        user["token_payload"] = payload
        return user

    except ValueError:
        raise HTTPException(status_code=401, detail="Utilisateur introuvable")
    finally:
        release_db_connection(conn)