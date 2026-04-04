# -*- coding: utf-8 -*-
from datetime import datetime, timedelta, timezone
from typing import Dict, Any
from argon2 import PasswordHasher
from utils.password import hash_password 
from utils.jwt import verify_refresh_token
from utils.jwt import create_access_token, verify_access_token, create_refresh_token , hash_token
from utils.crypto import sha256_hex
from schema.auth import RegisterIn, LoginIn , UserOut, TokensOut, AuthOut
from fastapi import HTTPException
from core.auth_repo import AuthRepo
from core.user_repo import UserRepo

ACCESS_TOKEN_EXPIRE_MINUTES = 60  

def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class AuthService:
    def __init__(self, conn):
        self.conn = conn
        self.ph = PasswordHasher()

    def register(self, payload: RegisterIn) -> UserOut:
      with self.conn.cursor() as cur:
            existing = AuthRepo.get_user_by_email(cur, payload.email)
            if existing:
                raise HTTPException(status_code=400, detail="Email déjà utilisé")

            pw_hash = hash_password(payload.password)

            data = payload.model_dump()
            data["password_hash"] = pw_hash
            data.pop("password", None)

            user = AuthRepo.insert_user(cur, data)

            return UserOut(
                id=user["id"],
                email=user["email"],
                first_name=user.get("first_name"),
                last_name=user.get("last_name"),
                pseudo=user.get("pseudo"),
                phone_number=user.get("phone_number"),
                city=user.get("city"),
                country=user.get("country"),
                is_active=user.get("is_active"),
                created_at=user.get("created_at"),
            )

    def login(self, payload: LoginIn) -> AuthOut: 
        with self.conn.cursor() as cur:
            u = AuthRepo.get_user_by_email(cur, payload.email)
            if not u or not u.get("is_active"):
                raise HTTPException(status_code=400, detail="Identifiants invalides")

            try:
                self.ph.verify(u["password_hash"], payload.password)
            except Exception:
                raise HTTPException(status_code=400, detail="Identifiants invalides")

            access = create_access_token({"user_id": u["id"], "email": u["email"]})
            refresh = create_refresh_token({"user_id": u["id"]}, days=15)

            exp = _now_utc() + timedelta(days=15)
            refresh_hash = sha256_hex(refresh)

            sid = AuthRepo.add_session(cur, int(u["id"]), refresh_hash, exp)
            if not sid:
                raise HTTPException(status_code=500, detail="Impossible de créer une session")

            user = UserOut(
                id=u["id"],
                email=u["email"],
                first_name=u.get("first_name"),
                last_name=u.get("last_name"),
                pseudo=u.get("pseudo"),
                is_active=u.get("is_active"),
            )

            return AuthOut(
                user=user,
                tokens=TokensOut(access_token=access, refresh_token=refresh),
            )


    def refresh_access_token(self , refresh_token: str) -> Dict[str, Any]:
            payload = verify_refresh_token(refresh_token)
            if not payload:
                raise HTTPException(status_code=401, detail="Refresh token invalide ou expiré")

            uid = payload.get("user_id") or payload.get("userId")
            if uid is None:
                raise HTTPException(status_code=401, detail="Refresh token incomplet")

            token_hash = sha256_hex(refresh_token)

            with self.conn.cursor() as cur:
                sess = AuthRepo.get_session_by_token_hash(cur, token_hash)
                if not sess:
                    raise HTTPException(status_code=401, detail="Session expirée ou déconnectée")

                access = create_access_token({"user_id": int(uid)})
                return {"access_token": access}

    def logout(self, refresh_token: str) -> Dict[str, str]:
        token_hash = sha256_hex(refresh_token)
        with self.conn.cursor() as cur:
            AuthRepo.delete_session_by_token_hash(cur, token_hash)
        return {"message": "Deconnexion effectuee"}


    def logout_all(self, refresh_token: str) -> Dict[str, str]:
        payload = verify_refresh_token(refresh_token)
        if not payload:
            raise HTTPException(status_code=401, detail="Refresh token invalide ou expiré")

        uid = payload.get("user_id") or payload.get("userId")
        if uid is None:
            raise HTTPException(status_code=401, detail="Refresh token incomplet")

        token_hash = sha256_hex(refresh_token)

        with self.conn.cursor() as cur:
            sess = AuthRepo.get_session_by_token_hash(cur, token_hash)
            if not sess:
                raise HTTPException(status_code=401, detail="Session expirée ou déconnectée")

            AuthRepo.delete_all_sessions_for_user(cur, int(uid))

        return {"message": "Deconnexion effectuee (toutes les sessions)"}


    def get_user_connected(self, acces_token: str) -> Dict[str, Any]:
        payload = verify_access_token(acces_token)
        if not payload:
            raise HTTPException(status_code=401, detail="Token invalide ou expire")
        
        uid = payload.get("user_id") or payload.get("userId")
        if uid is None:
            raise HTTPException(status_code=401, detail="Token incomplet (user_id)")
        uid = int(uid)

        with self.conn.cursor() as cur:
            sass = AuthRepo.get_active_session_by_user_id(cur, uid)
            if not sass:
                raise HTTPException(status_code=401, detail="Session expiree ou deconnecter")
            
            user = UserRepo.get_user_by_id(cur, uid)
            if not user :
                raise HTTPException(status_code=401, detail="Utilisateur introuvable")
            
            if user.get("is_active") is False:
                raise HTTPException(status_code=403, detail="Utilisateur desactiver")
            
            roles = UserRepo.get_role_codes_by_user_id(cur , uid)
            return {
                "id": user["id"],
                "email": user["email"],
                "first_name": user.get("first_name"),
                "last_name": user.get("last_name"),
                "pseudo": user.get("pseudo"),
                "is_active": user.get("is_active"),
                "created_at": user.get("created_at"),
                "roles": roles,
            }

    def me_from_access_token(self, access_token: str) -> Dict[str, Any]:
        payload = verify_access_token(access_token)
        if not payload:
            raise HTTPException(status_code=401, detail="Token invalide ou expiré")

        uid = payload.get("user_id") or payload.get("userId")
        if uid is None:
            raise HTTPException(status_code=401, detail="Token incomplet")

        try:
            user_id = int(uid)
        except (TypeError, ValueError):
            raise HTTPException(status_code=401, detail="Token invalide (user_id)")

        with self.conn.cursor() as cur:
            me = AuthRepo.fetch_me_if_session_active(cur, user_id)
            if not me:
                raise HTTPException(status_code=401, detail="Session expirée ou déconnectée")

            roles = AuthRepo.get_user_roles(cur, user_id)
            permissions = AuthRepo.get_user_permissions(cur, user_id)

            me["roles"] = roles
            me["permissions"] = permissions

           

            return me




