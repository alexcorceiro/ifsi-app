from pydantic import BaseModel, Field
from typing import List


class TagListItemOut(BaseModel):
    tag: str
    count: int


class TagsListOut(BaseModel):
    q: str
    limit: int
    offset: int
    favorite_only: bool
    total: int
    items: List[TagListItemOut] = Field(default_factory=list)


class TagsStatsOut(BaseModel):
    favorite_only: bool
    total_distinct_tags: int
    total_tag_assignments: int
    top_tags: List[TagListItemOut] = Field(default_factory=list)

class RenameTagIn(BaseModel):
    old_tag: str
    new_tag: str

class RenameTagOut(BaseModel):
    old_tag: str
    new_tag: str

class MergeTagsIn(BaseModel):
    source_tag: str
    target_tag: str

class MergeTagsOut(BaseModel):
    source_tag: str
    target_tag: str
    affected_sheets: int

class RemoveTagIn(BaseModel):
    tag: str

class RemoveTagOut(BaseModel):
    tag: str
    affected_sheets: int