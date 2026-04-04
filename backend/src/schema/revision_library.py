from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime

class LibrarySheetItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sheet_id: int
    title: str
    status: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    is_favorite: bool = False
    favorited_at: Optional[datetime] = None
    published_at: Optional[datetime] = None


class LibraryListOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str = ""
    tags: List[str] = []
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    sort: str
    order: str
    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)
    total: int = Field(..., ge=0)
    items: List[LibrarySheetItemOut]


class LibraryTagCountOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tag: str
    count: int = Field(..., ge=0)


class LibraryOverviewOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    favorites_count: int = Field(..., ge=0)
    published_count: int = Field(..., ge=0)
    recent_count: int = Field(..., ge=0)

    favorite_tags: List[LibraryTagCountOut]
    published_tags: List[LibraryTagCountOut]

    latest_favorites: List[LibrarySheetItemOut]
    latest_published: List[LibrarySheetItemOut]

class LibrarySheetItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sheet_id: int
    title: str
    status: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    is_favorite: bool = False
    favorited_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    viewed_at: Optional[datetime] = None


class LibraryListOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str = ""
    tags: List[str] = []
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    sort: str
    order: str
    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)
    total: int = Field(..., ge=0)
    items: List[LibrarySheetItemOut]


class LibraryTagCountOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tag: str
    count: int = Field(..., ge=0)


class LibraryOverviewOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    favorites_count: int = Field(..., ge=0)
    published_count: int = Field(..., ge=0)
    recent_count: int = Field(..., ge=0)

    favorite_tags: List[LibraryTagCountOut]
    published_tags: List[LibraryTagCountOut]

    latest_favorites: List[LibrarySheetItemOut]
    latest_published: List[LibrarySheetItemOut]


class SheetViewOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sheet_id: int
    viewed_at: datetime

class LibraryPreferencesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_sort: str = Field(..., min_length=1, max_length=30)
    default_order: str = Field(..., min_length=1, max_length=10)
    default_view_mode: str = Field(..., min_length=1, max_length=20)
    last_filters: Dict[str, Any] = Field(default_factory=dict)


class LibraryPreferencesOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    default_sort: str
    default_order: str
    default_view_mode: str
    last_filters: Dict[str, Any]
    updated_at: Optional[datetime] = None


class SavedLibraryViewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    scope: str = Field(..., min_length=1, max_length=20)  # all | favorites | published | recent
    filters_json: Dict[str, Any] = Field(default_factory=dict)
    sort: str = Field(..., min_length=1, max_length=30)
    order_dir: str = Field(..., min_length=1, max_length=10)
    view_mode: str = Field(..., min_length=1, max_length=20)  # list | grouped


class SavedLibraryViewPatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    scope: Optional[str] = Field(default=None, min_length=1, max_length=20)
    filters_json: Optional[Dict[str, Any]] = None
    sort: Optional[str] = Field(default=None, min_length=1, max_length=30)
    order_dir: Optional[str] = Field(default=None, min_length=1, max_length=10)
    view_mode: Optional[str] = Field(default=None, min_length=1, max_length=20)


class SavedLibraryViewOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    user_id: int
    name: str
    scope: str
    filters_json: Dict[str, Any]
    sort: str
    order_dir: str
    view_mode: str
    created_at: datetime
    updated_at: datetime


class SavedLibraryViewListOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int = Field(..., ge=0)
    items: List[SavedLibraryViewOut]

class LibraryGroupedItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sheet_id: int
    title: str
    status: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    is_favorite: bool = False
    favorited_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    viewed_at: Optional[datetime] = None


class LibraryGroupOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group_key: str
    group_label: str
    total_items: int = Field(..., ge=0)
    items: List[LibraryGroupedItemOut]


class LibraryGroupedListOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str = ""
    tags: List[str] = []
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    sort: str
    order: str
    group_by: str
    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)
    total_groups: int = Field(..., ge=0)
    groups: List[LibraryGroupOut]


class RelatedSheetOut(BaseModel):
    sheet_id: int
    title: str
    status: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    is_favorite: bool = False
    favorited_at: Optional[datetime] = None
    viewed_at: Optional[datetime] = None
    relevance_score: int


class RecentlyViewedRelatedOut(BaseModel):
    source_sheet_id: int
    total: int
    items: List[RelatedSheetOut]
