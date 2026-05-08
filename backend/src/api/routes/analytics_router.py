from fastapi import APIRouter

router = APIRouter(prefix="/analytics"  , tags=["analytics"])

from schema.Analytics_Schema import (
    AnalyticsOverviewOut,AnalyticsActivityOut, AnalyticsTargetsOut,AnalyticsTagsOut,
    AnalyticsStreakOut, AnalyticsHeatmapOut, RecommendationsOut, AnalyticsFunnelOut , AnalyticsWeakTopicsOut,
    AnalyticsLearningPatternOut, AnalyticsPredictedMasteryOut
)

from api.controller.analytics_controller import (
    get_analytics_overview, get_analytics_activity, 
    get_analytics_tags, get_analytics_targets,
    get_analytics_streak, get_analytics_funnel, get_analytics_heatmap,
    get_recommendations, get_analytics_weak_topics, get_analytics_learning_pattern,
    get_analytics_predicted_mastery
)

router.get("/overview", response_model=AnalyticsOverviewOut)(get_analytics_overview)
router.get("/activity", response_model=AnalyticsActivityOut)(get_analytics_activity)
router.get("/tags", response_model=AnalyticsTagsOut)(get_analytics_tags)
router.get("/targets", response_model=AnalyticsTargetsOut)(get_analytics_targets)

router.get("/streak", response_model=AnalyticsStreakOut)(get_analytics_streak)
router.get("/funnel", response_model=AnalyticsFunnelOut)(get_analytics_funnel)
router.get("/heatmap", response_model=AnalyticsHeatmapOut)(get_analytics_heatmap)
router.get("/recommendations", response_model=RecommendationsOut)(get_recommendations)
router.get("/weak_topics", response_model=AnalyticsWeakTopicsOut)(get_analytics_weak_topics)
router.get("/learning_pattern", response_model=AnalyticsLearningPatternOut)(get_analytics_learning_pattern)
router.get("/predicted_mastery", response_model=AnalyticsPredictedMasteryOut)(get_analytics_predicted_mastery)
