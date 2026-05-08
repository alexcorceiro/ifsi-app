from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Literal, field
from pydantic import BaseModel, Field, ConfigDict, field_validator
from dataclasses import dataclass

class SectionCandidate(BaseModel):
    position: int
    title: str
    content_md: Optional[str]
    section_type: str
    generation_mode: str
    source_page_start: int
    source_page_end: int
    page_nos: List[int]

class RenderedSlide(BaseModel):
    page_no: int
    title: str                  
    content_md: Optional[str]  
    slide_kind: str             
    bullet_count: int = 0       
    has_sub_bullets: bool = False
    word_count: int = 0
    is_empty: bool = False

class SlideSection(BaseModel):
    position: int
    title: str
    content_md: Optional[str]
    section_type: str           
    generation_mode: str        
    source_page_start: int
    source_page_end: int
    page_nos: List[int]
    slide_count: int = 0
    has_images: bool = False
    tags_hint: List[str] = field(default_factory=list) 