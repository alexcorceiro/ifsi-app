from core.ue_repo import UERepo
from  schema.ue_schema import (
    UECreatePayload,
    UEListResponse,
    UEUpdatePayload,
    UEDetailResponse,
    UECreateResult,
    UEDeleteResult
)

class UeService:
    @staticmethod
    def create_ue(conn, payload: UECreatePayload) -> UECreateResult:
        try:
            with conn.cursor() as cur:
                program = UERepo.get_program_by_id(cur, payload.program_id)

                if not program:
                    raise ValueError(f"Programme introuvable pour l'id {payload.program_id}.")

                existing = UERepo.get_ue_by_program_and_code(
                    cur,
                    program_id=payload.program_id,
                    code=payload.code,
                )
                if existing:
                    raise ValueError(
                        f"Une UE avec le code '{payload.code}' existe déjà pour ce programme."
                    )

                created = UERepo.create_ue(cur, payload=payload)

                conn.commit()
                return UECreateResult(ok=True, **created)

        except Exception:
            conn.rollback()
            raise

    @staticmethod
    def list_ues(
        conn,
        *,
        page: int = 1,
        page_size: int = 20,
        q: str | None = None,
        program_id: int | None = None,
        year_no: int | None = None,
        semester_no: int | None = None,
        is_active: bool | None = None,
    )-> UEListResponse:
        with conn.cursor() as cur:
            result = UERepo.list_ues(
                cur,
                page=page,
                page_size=page_size,
                q=q,
                program_id=program_id,
                year_no=year_no,
                semester_no=semester_no,
                is_active=is_active,
            )
            return UEListResponse(**result)
        
    @staticmethod
    def get_ue_detail(conn, ue_id: int) -> UEDetailResponse:
        with conn.cursor() as cur:
            result = UERepo.get_ue_detail(cur, ue_id)
            if not result:
                raise ValueError(f"UE introuvable pour l'id {ue_id}")
            return UEDetailResponse(**result)
        
    @staticmethod
    def update_ue(conn, ue_id: int, payload: UEUpdatePayload) -> UEDetailResponse:
        try:
            with conn.cursor() as cur:
                current = UERepo.get_ue_by_id(cur, ue_id)
                if not current:
                    raise ValueError(f"UE introuvable pour l'id {ue_id}.")

                target_program_id = (
                    payload.program_id
                    if payload.program_id is not None
                    else current["program_id"]
                )
                target_code = (
                    payload.code
                    if payload.code is not None
                    else current["code"]
                )

                program = UERepo.get_program_by_id(cur, target_program_id)
                if not program:
                    raise ValueError(
                        f"Programme introuvable pour l'id {target_program_id}."
                    )

                existing = UERepo.get_ue_by_program_and_code(
                    cur,
                    program_id=target_program_id,
                    code=target_code,
                )
                if existing and existing["id"] != ue_id:
                    raise ValueError(
                        f"Une UE avec le code '{target_code}' existe déjà pour ce programme."
                    )

                updated = UERepo.update_ue(cur, ue_id, payload=payload)
                if not updated:
                    raise ValueError(f"UE introuvable pour l'id {ue_id}.")

            conn.commit()
            return UEDetailResponse(**updated)

        except Exception:
            conn.rollback()
            raise

    @staticmethod
    def delete_ue(conn, ue_id: int) -> UEDeleteResult:
        try:
            with conn.cursor() as cur:
                deleted = UERepo.delete_ue(cur, ue_id)
                if not deleted:
                    raise ValueError(f"ue introuvable pour l'id {ue_id}")
                conn.commit()
                return UEDeleteResult(ok=True, id=ue_id)
        except Exception:
            conn.rollback()
            raise