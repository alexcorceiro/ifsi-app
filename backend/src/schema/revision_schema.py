from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, date 
from uuid import UUID

# --- Enums / Literals ---
SheetStatus = Literal["DRAFT", "PUBLISHED", "ARCHIVED"]
TargetType = Literal["ue", "course", "lesson", "section", "competency", "anatomy_node"]

SheetItemType = Literal[
    "BULLET", "DEFINITION", "FORMULA", "STEP", "WARNING", "EXAMPLE", "QA", "HEADING", "SECTION"
]

AssetType = Literal["IMAGE"]
AssetAnchor = Literal["PAGE", "ITEM", "ABSOLUTE"]


# =========================
# Revision Sheets
# =========================
class RevisionSheetCreateIn(BaseModel):
    # compat (ancien)
    course_id: Optional[int] = None
    version_id: Optional[int] = None

    # nouveau (générique)
    target_type: Optional[TargetType] = None
    target_id: Optional[int] = None

    title: str = Field(..., min_length=1)
    status: SheetStatus = "DRAFT"
    content_md: Optional[str] = None


class RevisionSheetUpdateIn(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    status: Optional[SheetStatus] = None
    content_md: Optional[str] = None
    version_id: Optional[int] = None
    target_type: Optional[TargetType] = None
    target_id: Optional[int] = None
    course_id: Optional[int] = None  # compat


class RevisionSheetOut(BaseModel):
    id: int
    course_id: Optional[int]
    version_id: Optional[int]
    target_type: Optional[str]
    target_id: Optional[int]
    title: str
    status: str
    content_md: Optional[str]

class FavoriteToggleOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sheet_id: int
    is_favorite: bool

class FavoritesListItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sheet_id: int
    title: str
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    favorited_at: datetime

class FavoritesListOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)
    total: int = Field(..., ge=0)
    items: List[FavoritesListItemOut]

# =========================
# Sheet Items (blocks)
# =========================
class RevisionSheetItemCreateIn(BaseModel):
    sheet_id: int
    item_type: SheetItemType = "BULLET"
    position: int = Field(1, ge=1)
    title: Optional[str] = None
    body_md: str = Field(..., min_length=1)

    source_id: Optional[int] = None
    page_start: Optional[int] = None
    page_end: Optional[int] = None


class RevisionSheetItemOut(BaseModel):
    id: int
    sheet_id: int
    item_type: str
    position: int
    title: Optional[str]
    body_md: str
    source_id: Optional[int]
    page_start: Optional[int]
    page_end: Optional[int]

class RevisionSheetOut(BaseModel):
    id: int
    course_id: Optional[int]
    version_id: Optional[int]
    target_type: Optional[str]
    target_id: Optional[int]
    title: str
    status: str
    content_md: Optional[str]
    tags: Optional[List[str]] = None

# =========================
# Sheet Assets (images)
# =========================
class SheetAssetCreateIn(BaseModel):
    sheet_id: int
    asset_type: AssetType = "IMAGE"

    source_id: Optional[int] = None
    file_url: Optional[str] = None

    anchor: AssetAnchor = "PAGE"
    anchor_item_id: Optional[int] = None

    page_no: int = Field(1, ge=1)
    x: float = 0
    y: float = 0
    w: float = 100
    h: float = 100
    z_index: int = 0

    caption_md: Optional[str] = None
    meta: Dict[str, Any] = {}


class SheetAssetOut(BaseModel):
    id: int
    sheet_id: int
    asset_type: str
    source_id: Optional[int]
    file_url: Optional[str]
    anchor: str
    anchor_item_id: Optional[int]
    page_no: int
    x: float
    y: float
    w: float
    h: float
    z_index: int
    caption_md: Optional[str]
    meta: Dict[str, Any]

class SheetItemBulkUpdateIn(BaseModel):
    id: int
    item_type: Optional[str] = None
    title: Optional[str] = None
    body_md: Optional[str] = None
    position: Optional[int] = Field(default=None, ge=0)

class SheetItemsBulkIn(BaseModel):
    updates: List[SheetItemBulkUpdateIn]

class SheetPublishOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sheet_id: int
    flashcards_total: int = Field(..., ge=0)
    flashcards_upserted: int = Field(..., ge=0)

    due_now: bool
    due_now_count: int = Field(..., ge=0)

    badge_first_publish_unlocked: bool
    next_url: str

class SrsScheduleLiteOut(BaseModel):
   
    model_config = ConfigDict(extra="forbid")

    interval_days: int = Field(..., ge=1)
    ease_factor: float = Field(..., ge=1.3)
    repetitions: int = Field(..., ge=0)
    due_at: datetime
    updated_at: Optional[datetime] = None

# =========================
# Notes
# =========================
class NoteCreateIn(BaseModel):
    owner_id: Optional[int] = None
    ue_id: Optional[int] = None
    lesson_id: Optional[int] = None
    title: str = Field(..., min_length=1)
    content_md: str = Field(..., min_length=1)
    is_ai_generated: bool = False
    sources: List[Dict[str, Any]] = []


class NoteOut(BaseModel):
    id: int
    owner_id: Optional[int]
    ue_id: Optional[int]
    lesson_id: Optional[int]
    title: str
    content_md: str
    is_ai_generated: bool
    sources: List[Dict[str, Any]]


# =========================
# Flashcards
# =========================
class FlashcardCreateIn(BaseModel):
    note_id: Optional[int] = None
    lesson_id: Optional[int] = None
    front_md: str = Field(..., min_length=1)
    back_md: str = Field(..., min_length=1)
    tags: List[str] = []

class FlashcardUpdateIn(BaseModel): 
    note_id: Optional[int] = None
    lesson_id: Optional[int] = None
    front_md: Optional[str] = Field(default=None, min_length=1)
    back_md: Optional[str] = Field(default=None, min_length=1)
    tags: Optional[List[str]] = None

class FlashcardOut(BaseModel):
    id: int
    note_id: Optional[int]
    lesson_id: Optional[int]
    front_md: str
    back_md: str
    tags: List[str]

class FlashcardsGenerateIn(BaseModel):
    sheet_id: int
    dry_run: bool = True
    tags: List[str] = []

class FlashcardDueItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flashcard_id: int
    front_md: str
    back_md: Optional[str] = None  # null si reveal=False

    schedule: SrsScheduleLiteOut
    next_due_at: Optional[datetime] = None


class FlashcardsDueOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: List[FlashcardDueItemOut] = Field(default_factory=list)
    due_count: int = Field(..., ge=0)

class FlashcardRevealIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meta: Dict[str, Any] = Field(default_factory=dict)


class FlashcardRevealOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flashcard_id: int
    back_md: str




# =========================
# SRS
# =========================
class GamificationOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    points: int = Field(..., ge=0)
    level: int = Field(..., ge=1)
    updated_at: datetime
    
class SrsScheduleOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    user_id: int
    flashcard_id: int

    interval_days: int = Field(..., ge=1)
    ease_factor: float = Field(..., ge=1.3)
    repetitions: int = Field(..., ge=0)

    due_at: datetime
    updated_at: Optional[datetime] = None


class SrsReviewIn(BaseModel):
    flashcard_id: int
    quality: int = Field(..., ge=0, le=5)
    meta: Dict[str, Any] = {}

class SrsInitIn(BaseModel):
    flashcard_ids: List[int] = []
    sheet_id: Optional[int] = None
    due_now: bool = True

    @model_validator(mode="after")
    def _validate_modes(self):
        has_sheet = self.sheet_id is not None
        has_ids = bool(self.flashcard_ids)
        if (has_sheet and has_ids) or (not has_sheet and not has_ids):
            raise ValueError("Fournir exactement un mode: sheet_id OU flashcard_ids.")
        return self
    

class SrsDueOut(BaseModel):
    items: List[Dict[str, Any]]
    due_count: int

class SrsReviewOut(BaseModel):
    review_id:int
    schedule: Dict[str, Any]

class SrsStatusOut(BaseModel):
    user_id: int
    due_now: int
    reviews_7d: int
    avg_quality_7d: float


class SrsReviewBulkIn(BaseModel):
    reviews: List[SrsReviewIn] = []


class SrsReviewBulkOut(BaseModel):
    updated: int
    schedules: List[Dict[str, Any]]

class SrsReviewResponseOut(BaseModel):
  
    model_config = ConfigDict(extra="forbid")

    review_id: int
    schedule: SrsScheduleOut
    gamification: Optional[GamificationOut] = None
    badges_unlocked: List[str] = Field(default_factory=list)


class SrsReviewBulkItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: int
    schedule: SrsScheduleOut


class SrsReviewBulkResponseOut(BaseModel):
  
    model_config = ConfigDict(extra="forbid")

    updated: int = Field(..., ge=0)
    items: List[SrsReviewBulkItemOut] = Field(default_factory=list)
    gamification: Optional[GamificationOut] = None
    badges_unlocked: List[str] = Field(default_factory=list)

class SrsStatsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    due_now: int = Field(..., ge=0)

    reviews_7d: int = Field(..., ge=0)
    avg_quality_7d: float = Field(..., ge=0.0, le=5.0)


class SrsTodayOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    date_paris: date

    reviewed_today: int = Field(..., ge=0)
    avg_quality_today: float = Field(..., ge=0.0, le=5.0)

    points_today: int = Field(..., ge=0)
    due_remaining: int = Field(..., ge=0)

    goal: int = Field(..., ge=1)
    remaining_to_goal: int = Field(..., ge=0)

class SrsTodayOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    date_paris: date

    reviewed_today: int = Field(..., ge=0)
    avg_quality_today: float = Field(..., ge=0.0, le=5.0)
    points_today: int = Field(..., ge=0)

    due_remaining: int = Field(..., ge=0)

    goal: int = Field(..., ge=1)
    remaining_to_goal: int = Field(..., ge=0)

    # bonus UX
    streak_days: Optional[int] = Field(default=None, ge=0)
    last_review_date: Optional[date] = None


class SessionStartIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(20, ge=1, le=100)
    force_new: bool = False
    meta: Dict[str, Any] = Field(default_factory=dict)


class SrsScheduleLiteOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    interval_days: int = Field(..., ge=1)
    ease_factor: float = Field(..., ge=1.3)
    repetitions: int = Field(..., ge=0)
    due_at: datetime
    updated_at: Optional[datetime] = None


class SessionCardOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    position: int = Field(..., ge=1)
    flashcard_id: int
    front_md: str
    back_md: Optional[str] = None
    schedule: SrsScheduleLiteOut


class SessionStartOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    total: int = Field(..., ge=0)
    reviewed: int = Field(..., ge=0)
    current: Optional[SessionCardOut] = None


class SessionRevealIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    flashcard_id: Optional[int] = None
    position: Optional[int] = None
    meta: Dict[str, Any] = Field(default_factory=dict)


class SessionRevealOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    position: int
    flashcard_id: int
    back_md: str


class SessionAnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    flashcard_id: Optional[int] = None
    position: Optional[int] = None
    quality: int = Field(..., ge=0, le=5)
    meta: Dict[str, Any] = Field(default_factory=dict)


class SessionAnswerOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    total: int = Field(..., ge=0)
    reviewed: int = Field(..., ge=0)
    schedule: Dict[str, Any]  
    next: Optional[SessionCardOut] = None
    completed: bool = False

class SessionAbortOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    status: str

class SessionGetOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    status: str
    total: int = Field(..., ge=0)
    reviewed: int = Field(..., ge=0)
    current: Optional[SessionCardOut] = None

class SessionHistoryItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    status: str
    limit_count: int = Field(..., ge=1)
    created_at: datetime
    completed_at: Optional[datetime] = None
    meta: Dict[str, Any] = Field(default_factory=dict)

class SessionHistoryOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: List[SessionHistoryItemOut] = Field(default_factory=list)
    total: int = Field(..., ge=0)


class SessionActiveOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    has_active: bool
    session: Optional[SessionGetOut] = None
    
class SessionSummaryOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    status: str

    created_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = Field(default=None, ge=0)

    total: int = Field(..., ge=0)
    reviewed: int = Field(..., ge=0)

    avg_quality: float = Field(..., ge=0.0, le=5.0)
    quality_dist: Dict[str, int] = Field(default_factory=dict)

    points_earned: int = Field(..., ge=0)

class SessionCompleteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    meta: Dict[str, Any] = Field(default_factory=dict)

class SessionCompleteOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID
    completed: bool
    summary: SessionSummaryOut
    goal_completed: bool = False
    bonus_points: int = Field(0, ge=0)

class EventItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    event_name: str
    event_props: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class EventsMeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: List[EventItemOut] = Field(default_factory=list)
    total: int = Field(..., ge=0)   

class ReorderMoveIn(BaseModel):
    item_id: int
    position: int = Field(ge=0)

class ReorderItemsIn(BaseModel):
    moves: List[ReorderMoveIn]

class BadgeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    label: str
    description: Optional[str] = None
    icon: Optional[str] = None
    earned_at: datetime


class GamificationProfileOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    points: int = Field(..., ge=0)
    level: int = Field(..., ge=1)
    streak_days: int = Field(..., ge=0)
    last_review_date: Optional[date] = None
    updated_at: datetime

    badges: List[BadgeOut] = Field(default_factory=list)


class LeaderboardEntryOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    points: int = Field(..., ge=0)
    level: int = Field(..., ge=1)
    streak_days: int = Field(..., ge=0)
    last_review_date: Optional[date] = None
    updated_at: datetime


class LeaderboardOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: List[LeaderboardEntryOut] = Field(default_factory=list)
    total: int = Field(..., ge=0)

# =========================
# Search + Tags
# =========================
class SheetTagsUpdateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tags: List[str] = []


class SheetTagsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sheet_id: int
    tags: List[str]


class RevisionSearchHitOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_favorite: bool = False
    hit_type: Literal["sheet", "item"]
    sheet_id: int
    item_id: Optional[int] = None
    title: str
    snippet: str
    rank: float = Field(..., ge=0)
    updated_at: Optional[datetime] = None
    tags: List[str] = []


class RevisionSearchOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str
    tags: List[str] = []
    status: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    favorite_only: bool = False
    sort: str = "rank"
    order: str = "desc"

    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)
    total: int = Field(..., ge=0)
    items: List[RevisionSearchHitOut]


class ScopeCountOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str
    count: int = Field(..., ge=0)

class SearchScopeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    favorite_only: bool = False
    mode: str = "strict"

    q: str
    tags: List[str] = []
    status: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[int] = None

    total_sheets: int = Field(..., ge=0)
    total_items: int = Field(..., ge=0)

    counts_by_status: List[ScopeCountOut]
    counts_by_target_type: List[ScopeCountOut]
    top_tags: List[ScopeCountOut]

class TagSuggestItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tag: str
    count: int = Field(..., ge=0)

class TagSuggestOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: str
    limit: int = Field(..., ge=1, le=50)
    favorite_only: bool = False
    items: List[TagSuggestItemOut]