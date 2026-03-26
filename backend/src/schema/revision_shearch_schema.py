from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime

class GroupedSearchItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int
    title: str
    snippet: str
    rank: float = Field(..., ge=0)

class GroupedSearchSheetOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_favorite: bool = False
    sheet_id: int
    title: str
    updated_at: Optional[datetime] = None
    tags: List[str] = []
    rank: float = Field(..., ge=0)

    items: List[GroupedSearchItemOut] = []

    sheet_snippet: str = ""

class RevisionSearchGroupedOut(BaseModel):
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

    per_sheet_limit: int = Field(..., ge=0, le=10)

    total_sheets: int = Field(..., ge=0)
    sheets: List[GroupedSearchSheetOut]
