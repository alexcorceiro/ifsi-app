from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime, date


class AnalyticsOverviewOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_searches: int = Field(..., ge=0)
    total_sheet_views: int = Field(..., ge=0)
    total_favorites: int = Field(..., ge=0)
    total_published: int = Field(..., ge=0)
    total_srs_reviews: int = Field(..., ge=0)
    last_activity_at: Optional[datetime] = None


class AnalyticsActivityDayOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: date
    searches: int = Field(..., ge=0)
    views: int = Field(..., ge=0)
    favorites: int = Field(..., ge=0)
    published: int = Field(..., ge=0)
    srs_reviews: int = Field(..., ge=0)


class AnalyticsActivityOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    days: int = Field(..., ge=1, le=365)
    items: List[AnalyticsActivityDayOut]


class AnalyticsTagOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tag: str
    views: int = Field(..., ge=0)
    favorites: int = Field(..., ge=0)
    published: int = Field(..., ge=0)
    score: int = Field(..., ge=0)


class AnalyticsTagsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(..., ge=1, le=100)
    items: List[AnalyticsTagOut]


class AnalyticsTargetOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_type: Optional[str] = None
    target_id: Optional[int] = None
    views: int = Field(..., ge=0)
    favorites: int = Field(..., ge=0)
    published: int = Field(..., ge=0)
    score: int = Field(..., ge=0)


class AnalyticsTargetsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(..., ge=1, le=100)
    items: List[AnalyticsTargetOut]

class AnalyticsStreakOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_streak: int = Field(..., ge=0)
    best_streak: int = Field(..., ge=0)
    last_active_day: Optional[date] = None


class AnalyticsFunnelOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    viewed_sheets: int = Field(..., ge=0)
    favorited_sheets: int = Field(..., ge=0)
    published_sheets: int = Field(..., ge=0)
    srs_reviews: int = Field(..., ge=0)


class AnalyticsHeatmapCellOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    weekday: int = Field(..., ge=1, le=7)
    hour: int = Field(..., ge=0, le=23)
    total: int = Field(..., ge=0)


class AnalyticsHeatmapOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    days: int = Field(..., ge=7, le=365)
    items: List[AnalyticsHeatmapCellOut]


class RecommendationItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sheet_id: int
    title: str
    status: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    recommendation_score: int = Field(..., ge=0)


class RecommendationsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(..., ge=1, le=50)
    items: List[RecommendationItemOut]

class AnalyticsWeakTopicOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tag: str
    reviews: int = Field(..., ge=0)
    avg_quality: float
    weakness_score: float


class AnalyticsWeakTopicsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(..., ge=1, le=50)
    items: List[AnalyticsWeakTopicOut]


class AnalyticsLearningPatternItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hour: int = Field(..., ge=0, le=23)
    reviews: int = Field(..., ge=0)
    avg_quality: float


class AnalyticsLearningPatternOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: List[AnalyticsLearningPatternItemOut]


class AnalyticsPredictedMasteryItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sheet_id: int
    title: str
    reviews: int = Field(..., ge=0)
    avg_quality: float
    mastery_score: float


class AnalyticsPredictedMasteryOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(..., ge=1, le=50)
    items: List[AnalyticsPredictedMasteryItemOut]