from typing import Any, Dict
from core.revision_srs_repo import RevisionSrsRepo
from core.gamification_repo import GamificationRepo



class FlashcardsService:
    def __init__(self, conn):
        self.conn = conn

    def reveal_back(self, user_id: int, flashcard_id: int, meta: Dict[str, Any]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            if not RevisionSrsRepo.user_has_schedule(cur, user_id, flashcard_id):
                raise ValueError("flashcard non initialisée pour cet utilisateur")

            card = RevisionSrsRepo.get_flashcard_back(cur, flashcard_id)
            if card is None:
                raise ValueError("flashcard introuvable")

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.log_reveal(cur, user_id, flashcard_id, meta or {})

            return {"flashcard_id": int(card["flashcard_id"]), "back_md": card["back_md"]}