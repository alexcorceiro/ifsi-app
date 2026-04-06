# api/controller/flashcards_controller.py
from fastapi import Depends, HTTPException
from utils.auth import get_current_user_id
from database.connection import get_db_connection, release_db_connection
from api.services.service_revision.Flashcards_service import FlashcardsService
from schema.revision_schema import FlashcardRevealIn

async def flashcard_reveal(flashcard_id: int, body: FlashcardRevealIn, uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = FlashcardsService(conn)
        res = service.reveal_back(user_id=uid, flashcard_id=flashcard_id, meta=body.meta)
        conn.commit()
        return res
    except ValueError as e:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)