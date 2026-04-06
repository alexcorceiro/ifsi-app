from __future__ import annotations
from psycopg2.extras import Json
from typing import Any, Dict, List, Optional, Tuple

def _fetchone_dict(cur):
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return dict(zip(cols, row))


def _fetchall_dict(cur) -> List[Dict[str, Any]]:
    rows = cur.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]

class AnalyticsRepo:

    @staticmethod
    def analytics_overview(cur, *, user_id: int) -> Dict[str, Any]:
        cur.execute(
            """
            WITH
                searches AS (
                    SELECT COUNT(*)::int AS total_searches, MAX(created_at) AS last_at
                    FROM analytics.events
                    WHERE user_id = %s
                    AND event_name = 'search_used'
                ),
                views AS (
                    SELECT COUNT(*)::int AS total_views, MAX(viewed_at) AS last_at
                    FROM revision.sheet_views
                    WHERE user_id = %s
                ),
                favorites AS (
                    SELECT COUNT(*)::int AS total_favorites, MAX(created_at) AS last_at
                    FROM revision.user_favorites
                    WHERE user_id = %s
                ),
                published AS (
                    SELECT COUNT(*)::int AS total_published, MAX(created_at) AS last_at
                    FROM analytics.events
                    WHERE user_id = %s
                    AND event_name = 'sheet_published'
                ),
                srs_reviews AS (
                    SELECT COUNT(*)::int AS total_srs_reviews, MAX(reviewed_at) AS last_at
                    FROM revision.srs_reviews
                    WHERE user_id = %s
                )
            SELECT
                COALESCE((SELECT total_searches FROM searches), 0) AS total_searches,
                COALESCE((SELECT total_views FROM views), 0) AS total_sheet_views,
                COALESCE((SELECT total_favorites FROM favorites), 0) AS total_favorites,
                COALESCE((SELECT total_published FROM published), 0) AS total_published,
                COALESCE((SELECT total_srs_reviews FROM srs_reviews), 0) AS total_srs_reviews,
                NULLIF(
                    GREATEST(
                        COALESCE((SELECT last_at FROM searches), 'epoch'::timestamptz),
                        COALESCE((SELECT last_at FROM views), 'epoch'::timestamptz),
                        COALESCE((SELECT last_at FROM favorites), 'epoch'::timestamptz),
                        COALESCE((SELECT last_at FROM published), 'epoch'::timestamptz),
                        COALESCE((SELECT last_at FROM srs_reviews), 'epoch'::timestamptz)
                    ),
                    'epoch'::timestamptz
                ) AS last_activity_at
            """,
            (user_id, user_id, user_id, user_id, user_id),
        )
        return _fetchone_dict(cur)
    
    @staticmethod
    def analytics_activity(
        cur,
        *,
        user_id: int,
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        days = max(1, min(int(days), 365))

        cur.execute(
            """
            WITH days AS (
                SELECT generate_series(
                    (CURRENT_DATE - (%s::int - 1) * INTERVAL '1 day')::date,
                    CURRENT_DATE::date,
                    INTERVAL '1 day'
                )::date AS day
            ),
            searches AS (
                SELECT created_at::date AS day, COUNT(*)::int AS cnt
                FROM analytics.events
                WHERE user_id = %s
                AND event_name = 'search_used'
                AND created_at::date >= CURRENT_DATE - (%s::int - 1)
                GROUP BY created_at::date
            ),
            views AS (
                SELECT viewed_at::date AS day, COUNT(*)::int AS cnt
                FROM revision.sheet_views
                WHERE user_id = %s
                AND viewed_at::date >= CURRENT_DATE - (%s::int - 1)
                GROUP BY viewed_at::date
            ),
            favorites AS (
                SELECT created_at::date AS day, COUNT(*)::int AS cnt
                FROM revision.user_favorites
                WHERE user_id = %s
                AND created_at::date >= CURRENT_DATE - (%s::int - 1)
                GROUP BY created_at::date
            ),
            published AS (
                SELECT created_at::date AS day, COUNT(*)::int AS cnt
                FROM analytics.events
                WHERE user_id = %s
                AND event_name = 'sheet_published'
                AND created_at::date >= CURRENT_DATE - (%s::int - 1)
                GROUP BY created_at::date
            ),
            reviews AS (
                SELECT reviewed_at::date AS day, COUNT(*)::int AS cnt
                FROM revision.srs_reviews
                WHERE user_id = %s
                AND reviewed_at::date >= CURRENT_DATE - (%s::int - 1)
                GROUP BY reviewed_at::date
            )
            SELECT
                d.day,
                COALESCE(s.cnt, 0) AS searches,
                COALESCE(v.cnt, 0) AS views,
                COALESCE(f.cnt, 0) AS favorites,
                COALESCE(p.cnt, 0) AS published,
                COALESCE(r.cnt, 0) AS srs_reviews
            FROM days d
            LEFT JOIN searches s ON s.day = d.day
            LEFT JOIN views v ON v.day = d.day
            LEFT JOIN favorites f ON f.day = d.day
            LEFT JOIN published p ON p.day = d.day
            LEFT JOIN reviews r ON r.day = d.day
            ORDER BY d.day ASC
            """,
            (days, user_id, days, user_id, days, user_id, days, user_id, days, user_id, days),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def analytics_tags(
        cur,
        *,
        user_id: int,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 100))

        cur.execute(
            """
            WITH view_tags AS (
                SELECT
                    tag,
                    COUNT(*)::int AS views
                FROM (
                    SELECT unnest(COALESCE(s.tags, ARRAY[]::text[])) AS tag
                    FROM revision.sheet_views v
                    JOIN revision.revision_sheets s ON s.id = v.sheet_id
                    WHERE v.user_id = %s
                ) x
                WHERE tag IS NOT NULL AND tag <> ''
                GROUP BY tag
            ),
            favorite_tags AS (
                SELECT
                    tag,
                    COUNT(*)::int AS favorites
                FROM (
                    SELECT unnest(COALESCE(s.tags, ARRAY[]::text[])) AS tag
                    FROM revision.user_favorites f
                    JOIN revision.revision_sheets s ON s.id = f.sheet_id
                    WHERE f.user_id = %s
                ) x
                WHERE tag IS NOT NULL AND tag <> ''
                GROUP BY tag
            ),
            published_tags AS (
                SELECT
                    tag,
                    COUNT(*)::int AS published
                FROM (
                    SELECT unnest(COALESCE(s.tags, ARRAY[]::text[])) AS tag
                    FROM analytics.events e
                    JOIN revision.revision_sheets s
                      ON s.id = ((e.event_props->>'sheet_id')::int)
                    WHERE e.user_id = %s
                      AND e.event_name = 'sheet_published'
                      AND e.event_props ? 'sheet_id'
                ) x
                WHERE tag IS NOT NULL AND tag <> ''
                GROUP BY tag
            ),
            all_tags AS (
                SELECT tag FROM view_tags
                UNION
                SELECT tag FROM favorite_tags
                UNION
                SELECT tag FROM published_tags
            )
            SELECT
                a.tag,
                COALESCE(v.views, 0) AS views,
                COALESCE(f.favorites, 0) AS favorites,
                COALESCE(p.published, 0) AS published,
                (COALESCE(v.views, 0) + COALESCE(f.favorites, 0) + COALESCE(p.published, 0))::int AS score
            FROM all_tags a
            LEFT JOIN view_tags v ON v.tag = a.tag
            LEFT JOIN favorite_tags f ON f.tag = a.tag
            LEFT JOIN published_tags p ON p.tag = a.tag
            ORDER BY score DESC, a.tag ASC
            LIMIT %s
            """,
            (user_id, user_id, user_id, limit),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def analytics_targets(
        cur,
        *,
        user_id: int,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 100))

        cur.execute(
            """
            WITH view_targets AS (
                SELECT
                    s.target_type,
                    s.target_id,
                    COUNT(*)::int AS views
                FROM revision.sheet_views v
                JOIN revision.revision_sheets s ON s.id = v.sheet_id
                WHERE v.user_id = %s
                GROUP BY s.target_type, s.target_id
            ),
            favorite_targets AS (
                SELECT
                    s.target_type,
                    s.target_id,
                    COUNT(*)::int AS favorites
                FROM revision.user_favorites f
                JOIN revision.revision_sheets s ON s.id = f.sheet_id
                WHERE f.user_id = %s
                GROUP BY s.target_type, s.target_id
            ),
            published_targets AS (
                SELECT
                    s.target_type,
                    s.target_id,
                    COUNT(*)::int AS published
                FROM analytics.events e
                JOIN revision.revision_sheets s
                  ON s.id = ((e.event_props->>'sheet_id')::int)
                WHERE e.user_id = %s
                  AND e.event_name = 'sheet_published'
                  AND e.event_props ? 'sheet_id'
                GROUP BY s.target_type, s.target_id
            ),
            all_targets AS (
                SELECT target_type, target_id FROM view_targets
                UNION
                SELECT target_type, target_id FROM favorite_targets
                UNION
                SELECT target_type, target_id FROM published_targets
            )
            SELECT
                a.target_type,
                a.target_id,
                COALESCE(v.views, 0) AS views,
                COALESCE(f.favorites, 0) AS favorites,
                COALESCE(p.published, 0) AS published,
                (COALESCE(v.views, 0) + COALESCE(f.favorites, 0) + COALESCE(p.published, 0))::int AS score
            FROM all_targets a
            LEFT JOIN view_targets v
              ON v.target_type IS NOT DISTINCT FROM a.target_type
             AND v.target_id IS NOT DISTINCT FROM a.target_id
            LEFT JOIN favorite_targets f
              ON f.target_type IS NOT DISTINCT FROM a.target_type
             AND f.target_id IS NOT DISTINCT FROM a.target_id
            LEFT JOIN published_targets p
              ON p.target_type IS NOT DISTINCT FROM a.target_type
             AND p.target_id IS NOT DISTINCT FROM a.target_id
            ORDER BY score DESC, a.target_type ASC NULLS LAST, a.target_id ASC NULLS LAST
            LIMIT %s
            """,
            (user_id, user_id, user_id, limit),
        )
        return _fetchall_dict(cur)
    
    @staticmethod
    def analytics_streak(cur, *, user_id: int) -> Dict[str, Any]:
        cur.execute(
            """
            WITH active_days AS (
                SELECT DISTINCT day
                FROM (
                    SELECT viewed_at::date AS day
                    FROM revision.sheet_views
                    WHERE user_id = %s

                    UNION

                    SELECT reviewed_at::date AS day
                    FROM revision.srs_reviews
                    WHERE user_id = %s

                    UNION

                    SELECT created_at::date AS day
                    FROM analytics.events
                    WHERE user_id = %s
                    AND event_name IN ('search_used', 'sheet_published')
                ) t
            ),
            ordered AS (
                SELECT
                    day,
                    ROW_NUMBER() OVER (ORDER BY day DESC) AS rn
                FROM active_days
            ),
            current_streak AS (
                SELECT COUNT(*)::int AS streak
                FROM ordered
                WHERE day = CURRENT_DATE - ((rn - 1) * INTERVAL '1 day')
            ),
            seq AS (
                SELECT
                    day,
                    (day - (ROW_NUMBER() OVER (ORDER BY day))::int) AS grp
                FROM active_days
            ),
            grouped AS (
                SELECT COUNT(*)::int AS len
                FROM seq
                GROUP BY grp
            )
            SELECT
                COALESCE((SELECT streak FROM current_streak), 0) AS current_streak,
                COALESCE((SELECT MAX(len) FROM grouped), 0) AS best_streak,
                (SELECT MAX(day) FROM active_days) AS last_active_day
            """,
            (user_id, user_id, user_id),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def analytics_funnel(cur, *, user_id: int) -> Dict[str, Any]:
        cur.execute(
            """
            WITH
            v AS (
                SELECT COUNT(DISTINCT sheet_id)::int AS viewed_sheets
                FROM revision.sheet_views
                WHERE user_id = %s
            ),
            f AS (
                SELECT COUNT(DISTINCT sheet_id)::int AS favorited_sheets
                FROM revision.user_favorites
                WHERE user_id = %s
            ),
            p AS (
                SELECT COUNT(DISTINCT ((event_props->>'sheet_id')::int))::int AS published_sheets
                FROM analytics.events
                WHERE user_id = %s
                  AND event_name = 'sheet_published'
                  AND event_props ? 'sheet_id'
            ),
            r AS (
                SELECT COUNT(*)::int AS srs_reviews
                FROM revision.srs_reviews
                WHERE user_id = %s
            )
            SELECT
                COALESCE((SELECT viewed_sheets FROM v), 0) AS viewed_sheets,
                COALESCE((SELECT favorited_sheets FROM f), 0) AS favorited_sheets,
                COALESCE((SELECT published_sheets FROM p), 0) AS published_sheets,
                COALESCE((SELECT srs_reviews FROM r), 0) AS srs_reviews
            """,
            (user_id, user_id, user_id, user_id),
        )
        return _fetchone_dict(cur)

    @staticmethod
    def analytics_heatmap(cur, *, user_id: int, days: int = 84) -> List[Dict[str, Any]]:
        days = max(7, min(int(days), 365))
        cur.execute(
            """
            WITH source_events AS (
                SELECT viewed_at AS at
                FROM revision.sheet_views
                WHERE user_id = %s
                AND viewed_at >= NOW() - (%s::int * INTERVAL '1 day')

                UNION ALL

                SELECT reviewed_at AS at
                FROM revision.srs_reviews
                WHERE user_id = %s
                AND reviewed_at >= NOW() - (%s::int * INTERVAL '1 day')

                UNION ALL

                SELECT created_at AS at
                FROM analytics.events
                WHERE user_id = %s
                AND created_at >= NOW() - (%s::int * INTERVAL '1 day')
                AND event_name IN ('search_used', 'sheet_published')
            )
            SELECT
                EXTRACT(ISODOW FROM at)::int AS weekday,
                EXTRACT(HOUR FROM at)::int AS hour,
                COUNT(*)::int AS total
            FROM source_events
            GROUP BY EXTRACT(ISODOW FROM at), EXTRACT(HOUR FROM at)
            ORDER BY weekday ASC, hour ASC
            """,
            (user_id, days, user_id, days, user_id, days),
        )
        return _fetchall_dict(cur)

    @staticmethod
    def recommendations(cur, *, user_id: int, limit: int = 12) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 50))
        cur.execute(
            """
            WITH tag_signals AS (
                SELECT tag, SUM(weight)::int AS score
                FROM (
                    SELECT unnest(COALESCE(s.tags, ARRAY[]::text[])) AS tag, 3 AS weight
                    FROM revision.user_favorites f
                    JOIN revision.revision_sheets s ON s.id = f.sheet_id
                    WHERE f.user_id = %s

                    UNION ALL

                    SELECT unnest(COALESCE(s.tags, ARRAY[]::text[])) AS tag, 2 AS weight
                    FROM revision.sheet_views v
                    JOIN revision.revision_sheets s ON s.id = v.sheet_id
                    WHERE v.user_id = %s

                    UNION ALL

                    SELECT unnest(COALESCE(s.tags, ARRAY[]::text[])) AS tag, 1 AS weight
                    FROM analytics.events e
                    JOIN revision.revision_sheets s
                      ON s.id = ((e.event_props->>'sheet_id')::int)
                    WHERE e.user_id = %s
                      AND e.event_name = 'sheet_published'
                      AND e.event_props ? 'sheet_id'
                ) x
                WHERE tag IS NOT NULL AND tag <> ''
                GROUP BY tag
            ),
            seen AS (
                SELECT sheet_id FROM revision.sheet_views WHERE user_id = %s
                UNION
                SELECT sheet_id FROM revision.user_favorites WHERE user_id = %s
                UNION
                SELECT ((event_props->>'sheet_id')::int) AS sheet_id
                FROM analytics.events
                WHERE user_id = %s
                  AND event_name = 'sheet_published'
                  AND event_props ? 'sheet_id'
            ),
            candidates AS (
                SELECT
                    s.id AS sheet_id,
                    s.title,
                    s.status,
                    s.target_type,
                    s.target_id,
                    s.updated_at,
                    COALESCE(s.tags, ARRAY[]::text[]) AS tags,
                    SUM(COALESCE(ts.score, 0))::int AS recommendation_score
                FROM revision.revision_sheets s
                LEFT JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) t(tag) ON TRUE
                LEFT JOIN tag_signals ts ON ts.tag = t.tag
                WHERE s.id NOT IN (SELECT sheet_id FROM seen)
                GROUP BY s.id, s.title, s.status, s.target_type, s.target_id, s.updated_at, s.tags
            )
            SELECT
                sheet_id,
                title,
                status,
                target_type,
                target_id,
                updated_at,
                tags,
                recommendation_score
            FROM candidates
            WHERE recommendation_score > 0
            ORDER BY recommendation_score DESC, updated_at DESC NULLS LAST, sheet_id DESC
            LIMIT %s
            """,
            (user_id, user_id, user_id, user_id, user_id, user_id, limit),
        )
        rows = _fetchall_dict(cur)
        for row in rows:
            row["tags"] = list(row.get("tags") or [])
        return rows
    
    @staticmethod
    def analytics_weak_topics(
        cur,
        *,
        user_id: int,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 50))

        cur.execute(
            """
            WITH tag_reviews AS (
                SELECT
                    t.tag,
                    r.quality
                FROM revision.srs_reviews r
                JOIN revision.flashcards f
                ON f.id = r.flashcard_id
                JOIN revision.revision_sheets s
                    ON s.id = f.source_id
                    CROSS JOIN LATERAL unnest(COALESCE(s.tags, ARRAY[]::text[])) AS t(tag)
                    WHERE r.user_id = %s
                    AND f.source_type = 'revision_sheet'
                    AND f.source_id IS NOT NULL
                )
                SELECT
                    tag,
                    COUNT(*)::int AS reviews,
                    AVG(quality)::float AS avg_quality,
                    (COUNT(*) * (5 - AVG(quality)))::float AS weakness_score
                FROM tag_reviews
                WHERE tag IS NOT NULL
                AND tag <> ''
                GROUP BY tag
                HAVING COUNT(*) >= 3
                ORDER BY weakness_score DESC, reviews DESC, tag ASC
                LIMIT %s
                """,
                (user_id, limit),
            )
        return _fetchall_dict(cur)
        
    @staticmethod
    def analytics_learning_pattern(
        cur,
        *,
        user_id: int,
    ) -> List[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                EXTRACT(HOUR FROM reviewed_at)::int AS hour,
                COUNT(*)::int AS reviews,
                AVG(quality)::float AS avg_quality
            FROM revision.srs_reviews
            WHERE user_id = %s
            GROUP BY EXTRACT(HOUR FROM reviewed_at)
            ORDER BY hour ASC
            """,
            (user_id,),
        )
        return _fetchall_dict(cur)
        
    @staticmethod
    def analytics_predicted_mastery(
        cur,
        *,
        user_id: int,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        limit = max(1, min(int(limit), 50))

        cur.execute(
            """
            SELECT
                s.id AS sheet_id,
                s.title,
                COUNT(r.id)::int AS reviews,
                AVG(r.quality)::float AS avg_quality,
                (AVG(r.quality) * LN(1 + COUNT(r.id)))::float AS mastery_score
            FROM revision.srs_reviews r
            JOIN revision.flashcards f
            ON f.id = r.flashcard_id
            JOIN revision.revision_sheets s
            ON s.id = f.source_id
            WHERE r.user_id = %s
            AND f.source_type = 'revision_sheet'
            AND f.source_id IS NOT NULL
            GROUP BY s.id, s.title
            HAVING COUNT(r.id) >= 5
            ORDER BY mastery_score DESC, reviews DESC, s.id DESC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return _fetchall_dict(cur)
        

    