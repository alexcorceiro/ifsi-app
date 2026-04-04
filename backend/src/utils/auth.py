# -*- coding: utf-8 -*-
from typing import Optional, List, Any, Dict

from fastapi import Header, HTTPException

from utils.jwt import verify_access_token
from database.connection import get_db_connection, release_db_connection
from core.auth_repo import AuthRepo
from api.services.user_service import UserService


def extract_bearer(authorization: Optional[str]) -> str:
    """
    Extrait le token depuis le header Authorization.
    Format attendu: Bearer <token>
    """
    if not authorization or not isinstance(authorization, str):
        raise HTTPException(status_code=401, detail="Authorization manquant")

    parts = authorization.strip().split(" ", 1)

    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Format Bearer invalide")

    token = parts[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Token manquant")

    return token


def require_bearer_payload(authorization: Optional[str]) -> Dict[str, Any]:
    """
    Vérifie le token d'accès et retourne le payload normalisé.
    """
    token = extract_bearer(authorization)
    payload = verify_access_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")

    uid = payload.get("user_id") or payload.get("userId")
    if uid is None:
        raise HTTPException(status_code=401, detail="Token incomplet (user_id)")

    try:
        payload["user_id"] = int(uid)
    except (TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Token invalide (user_id)")

    return payload


def require_bearer(authorization: Optional[str]) -> Dict[str, Any]:
    """
    Alias lisible: vérifie le bearer et retourne le payload.
    """
    return require_bearer_payload(authorization)


def get_current_user_id(
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
) -> int:
    payload = require_bearer_payload(authorization)
    return int(payload["user_id"])


def get_current_user(
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    include_acl: bool = False,
) -> Dict[str, Any]:
    """
    Retourne l'utilisateur courant à partir du token Bearer.
    Vérifie aussi qu'une session active existe encore en base.
    """
    payload = require_bearer_payload(authorization)
    uid = int(payload["user_id"])

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            if not AuthRepo.has_any_active_session(cur, uid):
                raise HTTPException(status_code=401, detail="Session expirée ou déconnectée")

        service = UserService(conn)
        user = service.get_user_by_id(uid, include_acl=include_acl)

        if not user:
            raise HTTPException(status_code=401, detail="Utilisateur introuvable")

        if user.get("is_active") is False:
            raise HTTPException(status_code=403, detail="Utilisateur désactivé")

        user["token_payload"] = payload
        return user

    except ValueError:
        raise HTTPException(status_code=401, detail="Utilisateur introuvable")
    finally:
        release_db_connection(conn)


def require_permissions(perms: List[str]):
    """
    Dépendance FastAPI: exige certaines permissions.
    Retourne l'user_id si OK.
    """
    def _dep(
        authorization: Optional[str] = Header(default=None, alias="Authorization"),
    ) -> int:
        payload = require_bearer_payload(authorization)
        uid = int(payload["user_id"])

        if not UserService.has_permissions(uid, perms):
            raise HTTPException(status_code=403, detail=f"Acces refuse (permission): {perms}")

        return uid

    return _dep


def require_any_role(roles: List[str]):
    """
    Dépendance FastAPI: exige au moins un rôle parmi la liste.
    Retourne l'user_id si OK.
    """
    def _dep(
        authorization: Optional[str] = Header(default=None, alias="Authorization"),
    ) -> int:
        payload = require_bearer_payload(authorization)
        uid = int(payload["user_id"])

        if not UserService.has_any_role(uid, roles):
            raise HTTPException(status_code=403, detail=f"Acces refuse (role): {roles}")

        return uid

    return _dep


# Alias pour compatibilité avec les anciens imports
require_roles = require_any_role


def require_perms_and_roles(
    perms: Optional[List[str]] = None,
    roles: Optional[List[str]] = None,
):
    """
    Dépendance FastAPI: exige à la fois permissions et/ou rôles.
    Retourne l'user_id si OK.
    """
    perms = perms or []
    roles = roles or []

    def _dep(
        authorization: Optional[str] = Header(default=None, alias="Authorization"),
    ) -> int:
        payload = require_bearer_payload(authorization)
        uid = int(payload["user_id"])

        if perms and not UserService.has_permissions(uid, perms):
            raise HTTPException(status_code=403, detail=f"Acces refuse (permission): {perms}")

        if roles and not UserService.has_any_role(uid, roles):
            raise HTTPException(status_code=403, detail=f"Acces refuse (role): {roles}")

        return uid

    return _dep