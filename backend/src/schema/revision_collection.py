from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime, date

class CollectionIn(BaseModel):
    name: str
    description: Optional[str] = None
    collection_type: str = "custom"
    goal: Optional[str] = None
    session_label: Optional[str] = None
    exam_date: Optional[date] = None
    priority: int = 3
    estimated_duration_minutes: Optional[int] = None

class CollectionPatchIn(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    collection_type: Optional[str] = None
    goal: Optional[str] = None
    session_label: Optional[str] = None
    exam_date: Optional[date] = None
    is_archived: Optional[bool] = None
    priority: Optional[int] = None
    estimated_duration_minutes: Optional[int] = None
    progress_percent: Optional[int] = None
    last_studied_at: Optional[datetime] = None


class CollectionItemAddIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sheet_id: int
    position: Optional[int] = 0


class CollectionItemSheetOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sheet_id: int
    title: str
    status: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    is_favorite: bool = False
    position: int
    added_at: datetime


class CollectionOut(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    collection_type: str
    goal: Optional[str] = None
    session_label: Optional[str] = None
    exam_date: Optional[date] = None
    is_archived: bool = False
    priority: int = 3
    estimated_duration_minutes: Optional[int] = None
    progress_percent: int = 0
    last_studied_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class CollectionDuplicateOut(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    collection_type: str
    goal: Optional[str] = None
    session_label: Optional[str] = None
    exam_date: Optional[date] = None
    is_archived: bool = False
    priority: int = 3
    estimated_duration_minutes: Optional[int] = None
    progress_percent: int = 0
    last_studied_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class CollectionListOut(BaseModel):
    total: int
    items: List[CollectionOut] = Field(default_factory=list)


class CollectionDetailItemOut(BaseModel):
    sheet_id: int
    title: str
    status: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = Field(default_factory=list)
    is_favorite: bool = False
    position: int
    added_at: datetime


class CollectionDetailOut(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    collection_type: str
    goal: Optional[str] = None
    session_label: Optional[str] = None
    exam_date: Optional[date] = None
    is_archived: bool = False
    priority: int = 3
    estimated_duration_minutes: Optional[int] = None
    progress_percent: int = 0
    last_studied_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    total_items: int
    items: List[CollectionDetailItemOut] = Field(default_factory=list)

class CollectionOverviewTagItemOut(BaseModel):
    tag: str
    count: int


class CollectionOverviewStatusItemOut(BaseModel):
    status: str
    count: int

class CollectionOverviewOut(BaseModel):
    collection_id: int
    total_items: int
    total_favorites: int
    total_distinct_tags: int
    total_targets: int
    top_tags: List[CollectionOverviewTagItemOut] = Field(default_factory=list)
    by_status: List[CollectionOverviewStatusItemOut] = Field(default_factory=list)

class CollectionItemAddOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    collection_id: int
    sheet_id: int
    position: int


class DeleteOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    deleted: bool