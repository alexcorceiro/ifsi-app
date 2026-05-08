from fastapi import APIRouter
from api.controller.ue_controller import (
    create_ue,
    list_ues,
    get_ue_detail,
    update_ue,
    delete_ue
)

router = APIRouter(prefix="/ue", tags=["ue"])

router.post("")(create_ue)
router.get("")(list_ues)
router.get("/{ue_id}")(get_ue_detail)
router.patch("/{ue_id}")(update_ue)
router.delete("/{ue_id}")(delete_ue)