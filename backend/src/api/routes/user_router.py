from fastapi import APIRouter, HTTPException, Header , Depends
from pydantic import BaseModel
from typing import Optional
from utils.auth import require_roles , require_permissions
from utils.jwt import verify_access_token
from api.controller import user_controller
from schema.auth import SetActiveIn
from utils.auth import get_current_user_id

router = APIRouter(prefix="/users", tags=["users"])

class UpdateMeIn(BaseModel):
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""

@router.get("/")
async def list_users(limit: int = 100, offset: int = 0, _uid: int = Depends(get_current_user_id)):
    return await user_controller.list_users(limit=limit, offset=offset)


@router.get("/me")
async def me(uid: int = Depends(get_current_user_id)):
    return await user_controller.get_user(user_id=uid, include_acl=True)
    
@router.patch("/me")
async def update_me(payload: UpdateMeIn, uid: int = Depends(get_current_user_id)):
    return await user_controller.update_user(user_id=uid, first_name=payload.first_name, last_name=payload.last_name)
    
@router.get("/{user_id}")
async def get_user(user_id: int, _uid: int = Depends(get_current_user_id)):
    return await user_controller.get_user(user_id=user_id, include_acl=True)


@router.patch("/{user_id}/active")
async def set_active(user_id: int, payload: SetActiveIn, _uid: int = Depends(get_current_user_id)):
    return await user_controller.set_user_active(user_id=user_id, is_active=payload.is_active)


@router.delete("/{user_id}")
async def delete_user(user_id: int, _uid: int = Depends(get_current_user_id)):
    return await user_controller.delete_user(user_id=user_id)