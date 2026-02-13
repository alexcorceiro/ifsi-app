from __future__ import annotations

import os
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from fastapi import Header, HTTPException
from jose import JWTError, jwt


# ---------------------------------------------------------------------
# Configuration: UNE SEULE source de vérité (ENV)
# ---------------------------------------------------------------------
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ISSUER = os.getenv("JWT_ISSUER", "ifsi-api")  # utile pour éviter tokens d'un autre projet

# ⚠️ IMPORTANT: en dev tu peux garder des defaults,
# mais si tu veux éviter TOUTE confusion, force l'ENV.
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me")
REFRESH_SECRET_KEY = os.getenv("JWT_REFRESH_SECRET_KEY", "dev-refresh-secret-change-me")

ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_MINUTES", "120"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_DAYS", "15"))


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _key_fp(key: str) -> str:
    """Fingerprint non sensible pour vérifier que tous les modules utilisent la même clé."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]


# ✅ Debug utile (à garder en dev)
print("[JWT][config] algo=", ALGORITHM, "issuer=", JWT_ISSUER,
      "access_key_fp=", _key_fp(SECRET_KEY),
      "refresh_key_fp=", _key_fp(REFRESH_SECRET_KEY))


# ---------------------------------------------------------------------
# Helpers: normalisation et encode/decode
# ---------------------------------------------------------------------
def _normalize_claims(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Uniformise les claims pour éviter userId vs user_id.
    """
    to_encode = dict(data)

    # rétro-compat : userId -> user_id
    if "user_id" not in to_encode and "userId" in to_encode:
        to_encode["user_id"] = to_encode.pop("userId")

    return to_encode


def _encode(payload: Dict[str, Any], *, key: str) -> str:
    return jwt.encode(payload, key, algorithm=ALGORITHM)


def _decode(token: str, *, key: str) -> Optional[Dict[str, Any]]:
    try:
        return jwt.decode(token, key, algorithms=[ALGORITHM])
    except JWTError as e:
        # ✅ log clair, sans leak du token
        print("[JWT][decode] failed:", repr(e))
        return None


# ---------------------------------------------------------------------
# Tokens: Access / Refresh
# ---------------------------------------------------------------------
def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
    minutes: Optional[int] = None,
) -> str:
    """
    Access token:
    - type = "access"
    - iss = JWT_ISSUER
    - iat, exp
    """

    base = _normalize_claims(data)

    if expires_delta is not None:
        expire = _now_utc() + expires_delta
    elif minutes is not None:
        expire = _now_utc() + timedelta(minutes=minutes)
    else:
        expire = _now_utc() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        **base,
        "type": "access",
        "iss": JWT_ISSUER,
        "iat": int(_now_utc().timestamp()),
        "exp": expire,
    }

    return _encode(payload, key=SECRET_KEY)


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Vérifie:
    - signature (SECRET_KEY)
    - type == access
    - iss == JWT_ISSUER (si présent)
    Normalise user_id.
    """
    payload = _decode(token, key=SECRET_KEY)
    if not payload:
        return None

    # type check
    t = payload.get("type")
    if t is not None and t != "access":
        print("[JWT][verify_access] wrong type:", t)
        return None

    # issuer check (si le token contient iss)
    iss = payload.get("iss")
    if iss is not None and iss != JWT_ISSUER:
        print("[JWT][verify_access] wrong issuer:", iss)
        return None

    # normalize user_id
    if "user_id" not in payload and "userId" in payload:
        payload["user_id"] = payload["userId"]

    return payload


def create_refresh_token(data: Dict[str, Any], days: int = REFRESH_TOKEN_EXPIRE_DAYS) -> str:
    """
    Refresh token:
    - type = "refresh"
    - iss = JWT_ISSUER
    - iat, exp
    """
    base = _normalize_claims(data)

    expire = _now_utc() + timedelta(days=days)
    payload = {
        **base,
        "type": "refresh",
        "iss": JWT_ISSUER,
        "iat": int(_now_utc().timestamp()),
        "exp": expire,
    }
    return _encode(payload, key=REFRESH_SECRET_KEY)


def verify_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    payload = _decode(token, key=REFRESH_SECRET_KEY)
    if not payload:
        return None

    t = payload.get("type")
    if t is not None and t != "refresh":
        print("[JWT][verify_refresh] wrong type:", t)
        return None

    iss = payload.get("iss")
    if iss is not None and iss != JWT_ISSUER:
        print("[JWT][verify_refresh] wrong issuer:", iss)
        return None

    if "user_id" not in payload and "userId" in payload:
        payload["user_id"] = payload["userId"]

    return payload


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


