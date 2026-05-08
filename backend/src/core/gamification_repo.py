import psycopg2
from psycopg2.extras import Json
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta, date

PARIS_TZ = ZoneInfo("Europe/Paris")

class GamificationRepo:
    @staticmethod
    def is_enabled(cur) -> bool:
        cur.execute("SELECT to_regclass('revision.gamification_users') AS t;")
        row = cur.fetchone()
        t = row["t"] if isinstance(row, dict) else row[0]
        return t is not None

    @staticmethod
    def ensure_user(cur, user_id: int) -> None:
        cur.execute(
            """
            INSERT INTO revision.gamification_users (user_id, points, level)
            VALUES (%s, 0, 1)
            ON CONFLICT (user_id) DO NOTHING
            """,
            (user_id,),
        )

    @staticmethod
    def add_points(cur, user_id: int, delta: int) -> Dict[str, Any]:
        cur.execute(
            """
            UPDATE revision.gamification_users
            SET points = points + %s,
                level = ((points + %s) / 100)::int + 1,
                updated_at = NOW()
            WHERE user_id = %s
            RETURNING user_id, points, level, updated_at, streak_days, last_review_date
            """,
            (delta, delta, user_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("gamification_users update a échoué")
        return row if isinstance(row, dict) else {
            "user_id": row[0], "points": row[1], "level": row[2], "updated_at": row[3]
        }

    @staticmethod
    def log_event(cur, user_id: int, event_name: str, event_props: Dict[str, Any], context: Dict[str, Any]) -> None:
        cur.execute(
            """
            INSERT INTO analytics.events (user_id, event_name, event_props, context)
            VALUES (%s, %s, %s::jsonb, %s::jsonb)
            """,
            (user_id, event_name, Json(event_props or {}), Json(context or {})),
        )

    @staticmethod
    def maybe_unlock_badges(cur, user_id: int, *, streak_days: Optional[int] = None) -> List[str]:
        """
        Safe: si badges/user_badges n'existent pas, retourne [] sans casser la review.
        """
        # Vérifie les 2 tables nécessaires
        cur.execute(
            """
            SELECT
              to_regclass('revision.badges') AS b,
              to_regclass('revision.user_badges') AS ub
            """
        )
        row = cur.fetchone()
        b = row["b"] if isinstance(row, dict) else row[0]
        ub = row["ub"] if isinstance(row, dict) else row[1]
        if b is None or ub is None:
            return []

        # total reviews
        cur.execute("SELECT COUNT(*) FROM revision.srs_reviews WHERE user_id=%s", (user_id,))
        total = int(cur.fetchone()[0])

        targets: List[str] = []
        if total >= 1:
            targets.append("first_review")
        if total >= 50:
            targets.append("review_50")
        if total >= 200:
            targets.append("review_200")

        if streak_days is not None:
            if streak_days >= 3:
                targets.append("streak_3")
            if streak_days >= 7:
                targets.append("streak_7")

        if not targets:
            return []

        # Insert badges (idempotent)
        cur.execute(
            """
            INSERT INTO revision.user_badges (user_id, badge_id)
            SELECT %s, b.id
            FROM revision.badges b
            WHERE b.code = ANY(%s)
            ON CONFLICT (user_id, badge_id) DO NOTHING
            """,
            (user_id, targets),
        )

        return targets
    
    @staticmethod
    def update_streak_paris(cur, user_id: int, now_utc: datetime) -> dict:
        today = now_utc.astimezone(PARIS_TZ).date()
        yesterday = today - timedelta(days=1)

        cur.execute(
            """
            SELECT streak_days, last_review_date
            FROM revision.gamification_users
            WHERE user_id=%s
            """,
            (user_id,),
        )
        row = cur.fetchone()
        if row is None:
            streak_days, last_date = 0, None
        else:
            if isinstance(row, dict):
                streak_days = int(row.get("streak_days") or 0)
                last_date = row.get("last_review_date")
            else:
                streak_days = int(row[0] or 0)
                last_date = row[1]

        was_new_day = False

        if last_date is None:
            streak_days = 1
            was_new_day = True
        elif last_date == today:
            # même jour => rien
            pass
        elif last_date == yesterday:
            streak_days += 1
            was_new_day = True
        else:
            streak_days = 1
            was_new_day = True

        if was_new_day:
            cur.execute(
                """
                UPDATE revision.gamification_users
                SET streak_days=%s, last_review_date=%s, updated_at=NOW()
                WHERE user_id=%s
                """,
                (streak_days, today, user_id),
            )

        return {
            "streak_days": streak_days,
            "last_review_date": today if was_new_day else last_date,
            "was_new_day": was_new_day,
        }
    @staticmethod
    def get_profile(cur, user_id: int) -> Optional[Dict[str, Any]]:
        cur.execute("""
        SELECT user_id, points, level, streak_days, last_review_date, updated_at
                    FROM revision.gamification_users
                    WHERE user_id = %s
        """,(user_id, ),)

        row = cur.fetchone()
        if row is None:
            return None
        if isinstance(row, dict):
            return row
        return {
            "user_id": row[0],
            "points": row[1],
            "level": row[2],
            "streak_days": row[3],
            "last_review_date": row[4],
            "updated_at": row[5],
        }
    @staticmethod
    def list_user_badges(cur, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Retourne les badges acquis par l'utilisateur.
        Safe si tables manquantes => []
        """
        cur.execute(
            """
            SELECT
              to_regclass('revision.user_badges') AS ub,
              to_regclass('revision.badges') AS b
            """
        )
        chk = cur.fetchone()
        ub = chk["ub"] if isinstance(chk, dict) else chk[0]
        b = chk["b"] if isinstance(chk, dict) else chk[1]
        if ub is None or b is None:
            return []

        cur.execute(
            """
            SELECT b.code, b.label, b.description, b.icon, ub.earned_at
            FROM revision.user_badges ub
            JOIN revision.badges b ON b.id = ub.badge_id
            WHERE ub.user_id = %s
            ORDER BY ub.earned_at DESC
            LIMIT %s
            """,
            (user_id, limit),
        )
        rows = cur.fetchall()
        if not rows:
            return []
        if isinstance(rows[0], dict):
            return rows
        # tuple fallback (rare)
        out = []
        for r in rows:
            out.append({
                "code": r[0],
                "label": r[1],
                "description": r[2],
                "icon": r[3],
                "earned_at": r[4],
            })
        return out
    
    @staticmethod
    def leaderboard(cur, limit: int = 20) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT user_id, points, level, streak_days, last_review_date, updated_at
            FROM revision.gamification_users
            ORDER BY points DESC, updated_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cur.fetchall()
        if not rows:
            return []
        if isinstance(rows[0], dict):
            return rows

        out = []
        for r in rows:
            out.append({
                "user_id": r[0],
                "points": r[1],
                "level": r[2],
                "streak_days": r[3],
                "last_review_date": r[4],
                "updated_at": r[5],
            })
        return out
    
    @staticmethod
    def log_reveal(cur, user_id: int, flashcard_id: int, meta: dict) -> None:
        GamificationRepo.log_event(
            cur,
            user_id,
            "flashcard_revealed",
            event_props={"flashcard_id": int(flashcard_id)},
            context={"meta": meta or {}},
        )

    @staticmethod
    def today_window_paris(now_utc: datetime):
        now_paris = now_utc.astimezone(PARIS_TZ)
        start_paris= now_paris.replace(hour=0, minute=0, second=0, microsecond=0)
        end_paris = start_paris + timedelta(days=1)
        return start_paris.astimezone(tz=ZoneInfo("UTC")), end_paris.astimezone(tz=ZoneInfo("UTC"))
    
    @staticmethod
    def stats_today(cur , user_id: int , start_utc: datetime, end_utc: datetime) -> dict:
        cur.execute(
            """
            SELECT COUNT(*)::int AS n, COALESCE(AVG(quality), 0)::float AS avgq
            FROM revision.srs_reviews
            WHERE user_id=%s AND reviewed_at >= %s AND reviewed_at < %s
            """,
            (user_id, start_utc, end_utc),
        )
        r = cur.fetchone()
        if isinstance(r, dict):
            reviewed_today = int(r["n"])
            avg_quality_today = float(r["avgq"])
        else:
            reviewed_today = int(r[0])
            avg_quality_today = float(r[1])
        
        cur.execute(
            """
            SELECT COUNT(*)::int
            FROM revision.srs_schedules
            WHERE user_id=%s AND due_at <= NOW()
            """,
            (user_id,),
        )
        due_remaining = int(cur.fetchone()[0])

        return {
            "reviewed_today": reviewed_today,
            "avg_quality_today": avg_quality_today,
            "due_remaining": due_remaining,
        }
    
    @staticmethod
    def ensure_badge(cur, code: str, label: str, desctiption: str = "", icon: str ="") -> int:
        cur.execute("""
            INSERT INTO revision.badges (code, label, description, icon)
                    VALUES (%s,%s,%s,%s)
                    ON CONFLICT (code) DO UPDATE SET
                    label = EXCLUDED.label,
                    description = EXCLUDED.description,
                    icon = EXCLUDED.icon
                RETURNING id
        """,(code, label, desctiption, icon),)
        row = cur.fetchone()
        if row is None:
            raise ValueError("ensure_badge n'a rien retourné")
        return int(row["id"]) if isinstance(row, dict) else int(row[0])
    
    @staticmethod
    def grant_badge_if_not_exists(cur, user_id: int, badge_id: int) -> bool:
        cur.execute("""
        INSERT INTO revision.user_badges (user_id, badge_id)
                    VALUES (%s, %s)
                    ON CONFLICT (user_id, badge_id) DO NOTHING
                    RETURNING id
        """,(user_id, badge_id),)
        return cur.fetchone() is not None
    
    @staticmethod
    def maybe_unlock_first_publish(cur, user_id: int) -> bool:
        badge_id = GamificationRepo.ensure_badge(
            cur,
            "first_publish",
            "Première fiche publiée",
            "Tu as publié ta première fiche de révision.",
            "sparkles",
        )
        unlocked = GamificationRepo.grant_badge_if_not_exists(cur, user_id, badge_id)
        if unlocked and GamificationRepo.is_enabled(cur):
            GamificationRepo.log_event(
                cur,
                user_id,
                "badge_unlocked",
                event_props={"code": "first_publish"},
                context={"meta": {"source": "sheet_publish"}},
            )
        return unlocked