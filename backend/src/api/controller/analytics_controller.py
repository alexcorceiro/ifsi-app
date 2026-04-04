from __future__ import annotations
from fastapi import Depends, HTTPException, Query
from database.connection import get_db_connection, release_db_connection
from utils.auth import get_current_user_id
from api.services.analytics.Analytics_users import AnalyticsService


async def get_analytics_overview(
        uid: int = Depends(get_current_user_id)
):
    conn = get_db_connection()
    try: 
        service = AnalyticsService(conn)
        return service.analytics_overview(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally: 
        release_db_connection(conn)

async def get_analytics_activity(days: int = Query(30, ge=1, le=365),
                                 uid: int = Depends(get_current_user_id),):
    conn = get_db_connection()
    try: 
        service = AnalyticsService(conn)
        return service.analytics_activity(user_id=uid, days=days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_analytics_tags(
        limit: int = Query(20, ge=1, le=100),
        uid: int = Depends(get_current_user_id)
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.anslytics_tags(user_id=uid, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_analytics_targets(
        limit: int = Query(20, ge=1, le=100),
        uid: int = Depends(get_current_user_id)
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_targets(user_id=uid, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_analytics_streak(uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_streak(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_analytics_funnel(uid: int = Depends(get_current_user_id)):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_funnel(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_analytics_heatmap(
    days: int = Query(84, ge=7, le=365),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_heatmap(user_id=uid, days=days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_recommendations(
    limit: int = Query(12, ge=1, le=50),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.recommendations(user_id=uid, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)

async def get_analytics_weak_topics(
    limit: int = Query(10, ge=1, le=50),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_weak_topics(user_id=uid, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_analytics_learning_pattern(
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_learning_pattern(user_id=uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)


async def get_analytics_predicted_mastery(
    limit: int = Query(10, ge=1, le=50),
    uid: int = Depends(get_current_user_id),
):
    conn = get_db_connection()
    try:
        service = AnalyticsService(conn)
        return service.analytics_predicted_mastery(user_id=uid, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        release_db_connection(conn)