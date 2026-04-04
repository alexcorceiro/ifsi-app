from __future__ import annotations
from typing import Any, Dict, Optional, List
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from core.revision_srs_repo import RevisionSrsRepo
from psycopg2.extras import Json , RealDictCursor
from core.gamification_repo import GamificationRepo


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)

def _to_float(x):
    if isinstance(x, Decimal):
        return float(x)
    return float(x)

def _sm2(interval_days: int, ease_factor, repetitions: int, quality: int):
    q = int(quality)
    ef = _to_float(ease_factor)

    ef = ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    if ef < 1.3:
        ef = 1.3

    if q < 3:
        return 1, ef, 0

    repetitions += 1
    if repetitions == 1:
        interval_days = 1
    elif repetitions == 2:
        interval_days = 6
    else:
        interval_days = int(round(interval_days * ef))
        if interval_days < 1:
            interval_days = 1

    return interval_days, ef, repetitions

def _points_for_quality(q: int) -> int:
    if q >= 5:
        return 3
    if q == 4:
        return 2
    if q == 3:
        return 1
    return 0



class RevisionSrsService:
    def __init__(self, conn):
        self.conn = conn

    # Flashcards
    def create_flashcard(self, payload: Dict[str, Any]) -> int:
        with self.conn.cursor() as cur:
            return RevisionSrsRepo.create_flashcard(cur, payload)

    def list_flashcards(self, *, lesson_id: Optional[int], note_id: Optional[int], tag: Optional[str], limit: int, offset: int):
        with self.conn.cursor() as cur:
            return RevisionSrsRepo.list_flashcards(cur, lesson_id=lesson_id, note_id=note_id, tag=tag, limit=limit, offset=offset)

    def get_flashcard_for_user(self, user_id: int, flashcard_id: int, reveal: bool) -> Dict[str, Any]:
        from psycopg2.extras import RealDictCursor
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            card = RevisionSrsRepo.get_flashcard(cur, flashcard_id)
            if card is None:
                raise ValueError("flashcard not found")

            sched = RevisionSrsRepo.get_schedule(cur, user_id, flashcard_id)
            if sched is None:
                raise ValueError("flashcard not initialized for this user")

            return {
                "flashcard_id": card["id"],
                "front_md": card["front_md"],
                "back_md": card["back_md"] if reveal else None,
                "tags": card.get("tags", []),
                "source_type": card.get("source_type"),
                "source_id": card.get("source_id"),
                "source_item_id": card.get("source_item_id"),
            }

    def update_flashcard(self, flashcard_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            updated = RevisionSrsRepo.update_flashcard(cur, flashcard_id, payload)
            if updated is None:
                card = RevisionSrsRepo.get_flashcard(cur, flashcard_id)
                if card is None:
                    raise ValueError("flashcard not found")
                return card
            return updated
        
    

    def delete_flashcard(self, flashcard_id: int) -> bool:
        with self.conn.cursor() as cur:
            ok = RevisionSrsRepo.delete_flashcard(cur, flashcard_id)
            if not ok:
                raise ValueError("flashcard not found")
            return True

  
    def due(self, user_id: int, limit: int = 20) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            items = RevisionSrsRepo.list_due(cur, user_id, limit)
            return {"items": items, "due_count": len(items)}
        
    def due_full(self, user_id: int, limit: int = 20, reveal: bool = False) -> Dict[str, Any]:
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            rows = RevisionSrsRepo.list_due_full_ui(cur, user_id=user_id, limit=limit, reveal=reveal)

            items = []
            for r in rows:
                items.append({
                    "flashcard_id": int(r["flashcard_id"]),
                    "front_md": r["front_md"],
                    "back_md": r.get("back_md"),  # None si reveal=False
                    "schedule": {
                        "interval_days": int(r["interval_days"]),
                        "ease_factor": _to_float(r["ease_factor"]),
                        "repetitions": int(r["repetitions"]),
                        "due_at": r["due_at"],
                        "updated_at": r.get("updated_at")
                    },
                    "next_due_at": None
                })

            return {"items": items, "due_count": len(items)}

    def review(self, user_id: int, flashcard_id: int, quality: int, meta: Dict[str, Any]) -> Dict[str, Any]:
        q = int(quality)
        if q < 0 or q > 5:
            raise ValueError("quality doit être entre 0 et 5")

        meta = meta or {}

        with self.conn.cursor() as cur:
            # 1) insert review
            cur.execute(
                """
                INSERT INTO revision.srs_reviews (user_id, flashcard_id, quality, meta)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (user_id, flashcard_id, q, Json(meta)),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("INSERT review n'a rien retourné")
            review_id = int(row["id"]) if isinstance(row, dict) else int(row[0])

            # 2) schedule existant
            cur.execute(
                """
                SELECT interval_days, ease_factor, repetitions
                FROM revision.srs_schedules
                WHERE user_id=%s AND flashcard_id=%s
                """,
                (user_id, flashcard_id),
            )
            sched = cur.fetchone()

            if sched:
                interval_days = int(sched[0])
                ease_factor = _to_float(sched[1])
                repetitions = int(sched[2])
            else:
                interval_days, ease_factor, repetitions = 1, 2.5, 0

            # 3) SM-2
            new_interval, new_ef, new_rep = _sm2(interval_days, ease_factor, repetitions, q)
            due_at = _now_utc() + timedelta(days=int(new_interval))

            # 4) upsert schedule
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
                (user_id, flashcard_id, int(new_interval), float(new_ef), int(new_rep), due_at),
            )
            srow = cur.fetchone()
            if not srow:
                raise ValueError("UPSERT schedule n'a rien retourné")

            schedule_out = {
                "id": int(srow[0]),
                "user_id": int(srow[1]),
                "flashcard_id": int(srow[2]),
                "interval_days": int(srow[3]),
                "ease_factor": _to_float(srow[4]),
                "repetitions": int(srow[5]),
                "due_at": srow[6],          # datetime
                "updated_at": srow[7],      # datetime|None
            }

            # 5) gamification + tracking (robuste)
            gamification = None
            badges = []

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.ensure_user(cur, user_id)

                base_delta = int(_points_for_quality(q))

                # streak: si la méthode n’existe pas encore, on ne casse pas
                streak_days = None
                streak_bonus = 0
                was_new_day = False

                if hasattr(GamificationRepo, "update_streak_paris"):
                    streak_info = GamificationRepo.update_streak_paris(cur, user_id, now_utc=_now_utc())
                    streak_days = int(streak_info["streak_days"])
                    was_new_day = bool(streak_info["was_new_day"])
                    streak_bonus = 5 if was_new_day else 0

                delta_total = base_delta + streak_bonus
                gamification = GamificationRepo.add_points(cur, user_id, delta_total)

                # event review
                event_props = {
                    "flashcard_id": int(flashcard_id),
                    "quality": q,
                    "points_delta": base_delta,
                    "streak_bonus": streak_bonus,
                    "interval_days": int(schedule_out["interval_days"]),
                    "due_at": str(schedule_out["due_at"]),
                }
                if streak_days is not None:
                    event_props["streak_days"] = streak_days

                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "srs_reviewed",
                    event_props=event_props,
                    context={"meta": meta},
                )

                # event jour validé (si streak dispo)
                if was_new_day:
                    GamificationRepo.log_event(
                        cur,
                        user_id,
                        "srs_day_completed",
                        event_props={
                            "streak_days": streak_days,
                            "bonus_points": streak_bonus,
                        },
                        context={"source": "single"},
                    )

                # badges
                if hasattr(GamificationRepo, "maybe_unlock_badges"):
                    badges = GamificationRepo.maybe_unlock_badges(cur, user_id, streak_days=streak_days)

            return {
                "review_id": review_id,
                "schedule": schedule_out,
                "gamification": gamification,
                "badges_unlocked": badges,
            }


    def stats(self, user_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            return RevisionSrsRepo.stats_7d(cur, user_id)
        
    def init_bulk(self, user_id: int, *, flashcard_ids: list[int], sheet_id: int | None, due_now: bool = True) -> dict:
        with self.conn.cursor() as cur:
            ids = list(flashcard_ids or [])
            if sheet_id is not None:
                ids.extend(RevisionSrsRepo.list_flashcard_ids_generated_by_sheet(cur, sheet_id))

            ids = sorted(set(int(x) for x in ids if x))
            total = len(ids)

            created = RevisionSrsRepo.bulk_init_schedules(cur, user_id, ids, due_now=due_now)
            skipped = total - created
            due_at = _now_utc() if due_now else (_now_utc() + timedelta(days=1))

            return {
                "total": total,
                "created": int(created),
                "skipped": int(skipped),
                "due_at": due_at.isoformat(),
            }
        
    @staticmethod
    def list_due_full(cur, user_id: int, limit: int, reveal: bool) -> List[Dict[str, Any]]:
        select_back = "f.back_md" if reveal else "NULL::text AS back_md"
        cur.execute(
            f"""
            SELECT
            f.id AS flashcard_id,
            f.front_md,
            {select_back},
            s.interval_days,
            s.ease_factor,
            s.repetitions,
            s.due_at
            FROM revision.srs_schedules s
            JOIN revision.flashcards f ON f.id = s.flashcard_id
            WHERE s.user_id=%s AND s.due_at <= NOW()
            ORDER BY s.due_at ASC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return cur.fetchall()
            

    def review_bulk(self, user_id: int, reviews: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not reviews:
            return {"updated": 0, "items": [], "gamification": None, "badges_unlocked": []}

        results: List[Dict[str, Any]] = []

        with self.conn.cursor() as cur:
            for r in reviews:
                fid = int(r["flashcard_id"])
                q = int(r["quality"])
                meta = r.get("meta") or {}

                if q < 0 or q > 5:
                    raise ValueError("quality doit être entre 0 et 5")

                # 1) insert review
                cur.execute(
                    """
                    INSERT INTO revision.srs_reviews (user_id, flashcard_id, quality, meta)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                    """,
                    (user_id, fid, q, Json(meta)),
                )
                row = cur.fetchone()
                if not row:
                    raise ValueError("INSERT review n'a rien retourné")
                review_id = int(row["id"]) if isinstance(row, dict) else int(row[0])

                # 2) schedule existant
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

                # 3) SM-2
                new_interval, new_ef, new_rep = _sm2(interval_days, ease_factor, repetitions, q)
                due_at = _now_utc() + timedelta(days=int(new_interval))

                # 4) upsert schedule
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
                if not srow:
                    raise ValueError("UPSERT schedule n'a rien retourné")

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

                results.append({"review_id": review_id, "schedule": schedule_out})

            # 5) gamification + tracking (bulk)
            gamification = None
            badges = []

            if GamificationRepo.is_enabled(cur):
                GamificationRepo.ensure_user(cur, user_id)

                base_delta_total = int(sum(_points_for_quality(int(r["quality"])) for r in reviews))

                streak_days = None
                streak_bonus = 0
                was_new_day = False

                if hasattr(GamificationRepo, "update_streak_paris"):
                    streak_info = GamificationRepo.update_streak_paris(cur, user_id, now_utc=_now_utc())
                    streak_days = int(streak_info["streak_days"])
                    was_new_day = bool(streak_info["was_new_day"])
                    streak_bonus = 5 if was_new_day else 0

                delta_total = base_delta_total + streak_bonus
                gamification = GamificationRepo.add_points(cur, user_id, delta_total)

                event_props = {
                    "count": len(reviews),
                    "points_delta": base_delta_total,
                    "streak_bonus": streak_bonus,
                    "qualities": [int(r["quality"]) for r in reviews],
                    "flashcard_ids": [int(r["flashcard_id"]) for r in reviews],
                }
                if streak_days is not None:
                    event_props["streak_days"] = streak_days

                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "srs_reviewed_bulk",
                    event_props=event_props,
                    context={"meta": {"source": "bulk"}},
                )

                if was_new_day:
                    GamificationRepo.log_event(
                        cur,
                        user_id,
                        "srs_day_completed",
                        event_props={
                            "streak_days": streak_days,
                            "bonus_points": streak_bonus,
                        },
                        context={"source": "bulk"},
                    )

                if hasattr(GamificationRepo, "maybe_unlock_badges"):
                    badges = GamificationRepo.maybe_unlock_badges(cur, user_id, streak_days=streak_days)

            return {
                "updated": len(results),
                "items": results,
                "gamification": gamification,
                "badges_unlocked": badges,
            }