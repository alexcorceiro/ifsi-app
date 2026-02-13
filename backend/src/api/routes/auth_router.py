from fastapi import APIRouter, HTTPException, Header, status
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from api.services import auth_service
from utils.auth import extract_bearer 
from slowapi import Limiter
from fastapi import Request, Depends
from schema.auth import LoginIn, RegisterIn, UserOut , LogoutOut, AccessTokenOut, RefreshIn
import traceback
from api.controller import auth_controller

router = APIRouter(prefix="/auth", tags=["auth"])

def limiter_dep(request:Request) -> Limiter:
    return request.app.state.limiter

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterIn):
    try:
        return await auth_controller.register(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail="Erreur d'inscription")

@router.post("/login")
async def login(payload: LoginIn):
    return await auth_controller.login(payload)

@router.post("/refresh", response_model=AccessTokenOut)
async def refresh(payload: RefreshIn):
    return await auth_controller.refresh(payload)


@router.post("/logout", response_model=LogoutOut)
async def logout(payload: RefreshIn):
    return await auth_controller.logout(payload)


@router.post("/logout_all", response_model=LogoutOut)
async def logout_all(payload: RefreshIn):
    return await auth_controller.logout_all(payload)

@router.get("/me")
async def me(authorization: Optional[str] = Header(default=None)):
    try:
        token = extract_bearer(authorization)
        return await auth_controller.me(token)
    except HTTPException:
        raise
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail="Erreur interne")