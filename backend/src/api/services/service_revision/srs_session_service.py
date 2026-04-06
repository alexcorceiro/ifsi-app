from __future__ import annotations
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4, UUID
from datetime import timedelta
from decimal import Decimal
from datetime import datetime, timezone
from psycopg2.extras import Json

from core.srs_session_repo import SrsSessionRepo
from core.revision_srs_repo import RevisionSrsRepo
from core.gamification_repo import GamificationRepo

SESSION_TTL_SECONDS = 6 * 60 * 60  # 6h

def _to_float(x):
    if isinstance(x, Decimal):
        return float(x)
    return float(x)

def _now_utc() -> datetime:
    return datetime.now(timezone.utc)

def _sm2(interval_days: int, ease_factor: float, repetitions: int, quality: int) -> Tuple[int, float, int]:
  
    q = int(quality)
    if q < 0 or q > 5:
        raise ValueError("quality doit être entre 0 et 5")

    ef = float(ease_factor)
    rep = int(repetitions)
    itv = int(interval_days)

    
    ef = ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    if ef < 1.3:
        ef = 1.3

    if q < 3:
        
        rep = 0
        itv = 1
    else:
        rep += 1
        if rep == 1:
            itv = 1
        elif rep == 2:
            itv = 6
        else:
            itv = int(round(itv * ef))
            if itv < 1:
                itv = 1

    return itv, ef, rep



class SrsSessionService:
    def __init__(self, conn):
        self.conn = conn

    def start(self, user_id: int, limit: int, meta: Dict[str, Any], force_new: bool = False) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            limit = int(limit)
            if limit < 1:
                limit = 1
            if limit > 100:
                limit = 100

            # 0) lock transactionnel (anti double start)
            SrsSessionRepo.lock_user_session(cur, user_id)
            SrsSessionRepo.expire_old_active_sessions(cur, user_id, SESSION_TTL_SECONDS)
            active_id = SrsSessionRepo.find_active_session_id(cur, user_id)

            if active_id is not None and not force_new:
                # idempotent: on renvoie l'état de la session active
                # (réutilise la logique get() existante)
                return self.get(user_id=user_id, session_id=active_id)

            # 2) si force_new et active existante => abort l’ancienne
            if active_id is not None and force_new:
                SrsSessionRepo.abort_session(cur, active_id, user_id)

                if GamificationRepo.is_enabled(cur):
                    GamificationRepo.log_event(
                        cur,
                        user_id,
                        "srs_session_aborted_auto",
                        event_props={"session_id": str(active_id), "reason": "force_new_start"},
                        context={"meta": meta or {}},
                    )

            # 3) calcule due ids
            flashcard_ids = RevisionSrsRepo.list_due_ids(cur, user_id, limit=limit)

            # 4) crée nouvelle session
            session_id = uuid4()
            SrsSessionRepo.create_session(cur, session_id, user_id, limit_count=limit, meta=meta or {})
            SrsSessionRepo.bulk_insert_items(cur, session_id, flashcard_ids)

            total = len(flashcard_ids)
            reviewed = 0

            current = None
            if total > 0:
                item = SrsSessionRepo.get_item_by_position(cur, session_id, 1)
                data = RevisionSrsRepo.get_due_item_data(cur, user_id, int(item["flashcard_id"]))
                current = {
                    "position": 1,
                    "flashcard_id": int(data["flashcard_id"]),
                    "front_md": data["front_md"],
                    "back_md": None,
                    "schedule": {
                        "interval_days": int(data["interval_days"]),
                        "ease_factor": _to_float(data["ease_factor"]),
                        "repetitions": int(data["repetitions"]),
                        "due_at": data["due_at"],
                        "updated_at": data["updated_at"],
                    },
                }

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "srs_session_started",
                    event_props={"session_id": str(session_id), "total": total, "limit": limit, "force_new": bool(force_new)},
                    context={"meta": meta or {}},
                )

            if active_id is not None and not force_new:
                return self.get(user_id=user_id, session_id=active_id)

        
    def _resolve_item(self, cur, session_id: UUID, user_id: int, flashcard_id: Optional[int], position: Optional[int]) -> Dict[str, Any]:
        sess = SrsSessionRepo.get_session(cur, session_id, user_id)
        if sess is None:
            raise ValueError("session introuvable")
        if sess["status"] != "ACTIVE":
            raise ValueError("session non active")

        item = None
        if position is not None:
            item = SrsSessionRepo.get_item_by_position(cur, session_id, int(position))
        elif flashcard_id is not None:
            item = SrsSessionRepo.get_item_by_flashcard(cur, session_id, int(flashcard_id))
        else:
            reviewed = SrsSessionRepo.count_reviewed(cur, session_id)
            item = SrsSessionRepo.get_item_by_position(cur, session_id, reviewed + 1)

        if item is None:
            raise ValueError("item session introuvable")
        return item

    def reveal(self, user_id: int, session_id: UUID, flashcard_id: Optional[int], position: Optional[int], meta: Dict[str, Any]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            item = self._resolve_item(cur, session_id, user_id, flashcard_id, position)
            pos = int(item["position"])
            fid = int(item["flashcard_id"])

            SrsSessionRepo.mark_revealed(cur, session_id, pos)

            card = RevisionSrsRepo.get_flashcard_back(cur, fid)
            if card is None:
                raise ValueError("flashcard introuvable")

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "flashcard_revealed",
                    event_props={"session_id": str(session_id), "position": pos, "flashcard_id": fid},
                    context={"meta": meta or {}},
                )

            return {"session_id": session_id, "position": pos, "flashcard_id": fid, "back_md": card["back_md"]}

    def answer(self, user_id: int, session_id: UUID, flashcard_id: Optional[int], position: Optional[int], quality: int, meta: Dict[str, Any]) -> Dict[str, Any]:
       
        q = int(quality)
        if q < 0 or q > 5:
            raise ValueError("quality doit être entre 0 et 5")

        with self.conn.cursor() as cur:
            item = self._resolve_item(cur, session_id, user_id, flashcard_id, position)
            pos = int(item["position"])
            fid = int(item["flashcard_id"])

            if item.get("revealed_at") is None:
                raise ValueError("réponse non révélée (reveal requis)")

            cur.execute(
                """
                INSERT INTO revision.srs_reviews (user_id, flashcard_id, quality, meta)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (user_id, fid, q, Json(meta or {})),
            )
            rr = cur.fetchone()
            if rr is None:
                raise ValueError("INSERT review a échoué")
            review_id = int(rr["id"]) if isinstance(rr, dict) else int(rr[0])

            cur.execute(
                """
                SELECT interval_days, ease_factor, repetitions
                FROM revision.srs_schedules
                WHERE user_id=%s AND flashcard_id=%s
                """,
                (user_id, fid),
            )
            sched = cur.fetchone()
            if sched:
                interval_days = int(sched[0])
                ease_factor = _to_float(sched[1])
                repetitions = int(sched[2])
            else:
                interval_days, ease_factor, repetitions = 1, 2.5, 0

            new_interval, new_ef, new_rep = _sm2(interval_days, ease_factor, repetitions, q)
            due_at = _now_utc() + timedelta(days=int(new_interval))

            cur.execute(
                """
                INSERT INTO revision.srs_schedules
                  (user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (user_id, flashcard_id)
                DO UPDATE SET
                  interval_days=EXCLUDED.interval_days,
                  ease_factor=EXCLUDED.ease_factor,
                  repetitions=EXCLUDED.repetitions,
                  due_at=EXCLUDED.due_at,
                  updated_at=NOW()
                RETURNING id, user_id, flashcard_id, interval_days, ease_factor, repetitions, due_at, updated_at
                """,
                (user_id, fid, int(new_interval), float(new_ef), int(new_rep), due_at),
            )
            srow = cur.fetchone()
            if srow is None:
                raise ValueError("UPSERT schedule a échoué")

            schedule_out = {
                "id": int(srow[0]),
                "user_id": int(srow[1]),
                "flashcard_id": int(srow[2]),
                "interval_days": int(srow[3]),
                "ease_factor": _to_float(srow[4]),
                "repetitions": int(srow[5]),
                "due_at": srow[6],
                "updated_at": srow[7],
            }

            SrsSessionRepo.mark_reviewed(cur, session_id, pos, review_id)

            total = SrsSessionRepo.count_items(cur, session_id)
            reviewed = SrsSessionRepo.count_reviewed(cur, session_id)

            next_item = None
            completed = False
            if reviewed >= total:
                SrsSessionRepo.complete_session(cur, session_id)
                completed = True
            else:
                ni = SrsSessionRepo.get_item_by_position(cur, session_id, reviewed + 1)
                data = RevisionSrsRepo.get_due_item_data(cur, user_id, ni["flashcard_id"])
                next_item = {
                    "position": int(ni["position"]),
                    "flashcard_id": int(data["flashcard_id"]),
                    "front_md": data["front_md"],
                    "back_md": None,
                    "schedule": {
                        "interval_days": int(data["interval_days"]),
                        "ease_factor": _to_float(data["ease_factor"]),
                        "repetitions": int(data["repetitions"]),
                        "due_at": data["due_at"],
                        "updated_at": data["updated_at"],
                    },
                }

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "srs_session_answered",
                    event_props={"session_id": str(session_id), "position": pos, "flashcard_id": fid, "quality": q},
                    context={"meta": meta or {}},
                )

            return {
                "session_id": session_id,
                "total": total,
                "reviewed": reviewed,
                "schedule": schedule_out,
                "next": next_item,
                "completed": completed,
            }
        
    def abort(self, user_id: int, session_id) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            sess = SrsSessionRepo.get_session(cur, session_id, user_id)
            if sess is None:
                raise ValueError("session introuvable")
            if sess["status"] != "ACTIVE":
                return {"session_id": session_id, "status": sess["status"]}

            SrsSessionRepo.abort_session(cur, session_id, user_id)
            return {"session_id": session_id, "status": "ABORTED"}

    def get(self, user_id: int, session_id) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            sess = SrsSessionRepo.get_session(cur, session_id, user_id)
            if sess is None:
                raise ValueError("session introuvable")

            total = SrsSessionRepo.count_items(cur, session_id)
            reviewed = SrsSessionRepo.count_reviewed(cur, session_id)

            current = None
            if sess["status"] == "ACTIVE":
                next_pos = SrsSessionRepo.next_unreviewed_position(cur, session_id)
                if next_pos is not None:
                    item = SrsSessionRepo.get_item_by_position(cur, session_id, next_pos)
                    data = RevisionSrsRepo.get_due_item_data(cur, user_id, int(item["flashcard_id"]))
                    current = {
                        "position": int(next_pos),
                        "flashcard_id": int(data["flashcard_id"]),
                        "front_md": data["front_md"],
                        "back_md": None,
                        "schedule": {
                            "interval_days": int(data["interval_days"]),
                            "ease_factor": _to_float(data["ease_factor"]),
                            "repetitions": int(data["repetitions"]),
                            "due_at": data["due_at"],
                            "updated_at": data["updated_at"],
                        },
                    }

            return {
                "session_id": session_id,
                "status": sess["status"],
                "total": total,
                "reviewed": reviewed,
                "current": current,
            }

    def history(self, user_id: int, limit: int = 20) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            limit = int(limit)
            if limit < 1:
                limit = 1
            if limit > 100:
                limit = 100

            rows = SrsSessionRepo.list_history(cur, user_id, limit=limit)
            items = []
            for r in rows:
                sid = r["id"] if isinstance(r, dict) else r["id"]
                items.append({
                    "session_id": sid,
                    "status": r["status"] if isinstance(r, dict) else r["status"],
                    "limit_count": int(r["limit_count"] if isinstance(r, dict) else r["limit_count"]),
                    "created_at": r["created_at"] if isinstance(r, dict) else r["created_at"],
                    "completed_at": r.get("completed_at") if isinstance(r, dict) else r["completed_at"],
                    "meta": r.get("meta") if isinstance(r, dict) else r["meta"],
                })

            return {"items": items, "total": len(items)}
    
    def resume(self, user_id: int, session_id):
        with self.conn.cursor() as cur:

            SrsSessionRepo.lock_user_session(cur, user_id)
            SrsSessionRepo.expire_old_active_sessions(cur, user_id, SESSION_TTL_SECONDS)

            sess = SrsSessionRepo.get_session(cur, session_id, user_id)
            if sess is None:
                raise ValueError("session introuvable")

            status = sess["status"]
            total = SrsSessionRepo.count_items(cur, session_id)
            reviewed = SrsSessionRepo.count_reviewed(cur, session_id)

            if total == 0:
                if status == "ACTIVE":
                    SrsSessionRepo.complete_session(cur, session_id)
                    status = "COMPLETED"
                return {
                    "session_id": session_id,
                    "status": status,
                    "total": 0,
                    "reviewed": 0,
                    "current": None,
                }

            if status == "COMPLETED":
                raise ValueError("session déjà terminée")

            if status == "ABORTED":
                if reviewed >= total:
                    raise ValueError("session déjà terminée")
                SrsSessionRepo.set_status_active(cur, session_id, user_id)
                status = "ACTIVE"

            current = None
            if status == "ACTIVE":
                next_pos = SrsSessionRepo.next_unreviewed_position(cur, session_id)
                if next_pos is not None:
                    item = SrsSessionRepo.get_item_by_position(cur, session_id, next_pos)
                    data = RevisionSrsRepo.get_due_item_data(cur, user_id, int(item["flashcard_id"]))
                    current = {
                        "position": int(next_pos),
                        "flashcard_id": int(data["flashcard_id"]),
                        "front_md": data["front_md"],
                        "back_md": None,
                        "schedule": {
                            "interval_days": int(data["interval_days"]),
                            "ease_factor": _to_float(data["ease_factor"]),
                            "repetitions": int(data["repetitions"]),
                            "due_at": data["due_at"],
                            "updated_at": data["updated_at"],
                        },
                    }

            return {
                "session_id": session_id,
                "status": status,
                "total": total,
                "reviewed": reviewed,
                "current": current,
            }
    def active(self, user_id: int):
        with self.conn.cursor() as cur:
            SrsSessionRepo.lock_user_session(cur, user_id)
            SrsSessionRepo.expire_old_active_sessions(cur, user_id, SESSION_TTL_SECONDS)

            sid = SrsSessionRepo.find_active_session_id(cur, user_id)
            if sid is None:
                return {"has_active": False, "session": None}

            session_data = self.get(user_id=user_id, session_id=sid)
            return {"has_active": True, "session": session_data}