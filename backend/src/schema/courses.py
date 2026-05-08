from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Literal, field
from pydantic import BaseModel, Field, ConfigDict, field_validator
from dataclasses import dataclass

CourseDocMode = Literal["CLASSIC", "SLIDE", "SEMI_MANUAL", "MANUAL"]
CourseStatus = Literal["DRAFT", "PUBLISHED", "ARCHIVED"]
SourceType = Literal["UPLOAD", "IMPORT", "ADMIN", "EXTERNAL"]
CourseSourceRole = Literal["PRIMARY", "SLIDES", "HANDOUT", "ANNEX", "EXAMS", "OTHER"]
ImagesPolicy = Literal["AUTO", "SEMI_MANUAL", "PRUDENT"]



class SourceReprocessResponse(BaseModel):
    ok: bool = True
    source_id: int
    pages_updated: int
    media_inserted: int
    checksum_md5: Optional[str] = None
    page_count: Optional[int] = None
    used_uploaded_pdf: bool

class PageMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")
    page_no: int = Field(..., ge=1)
    n_words: Optional[int] = Field(default=None, ge=0)
    n_drawings: Optional[int] = Field(default=None, ge=0)
    is_slide_like: Optional[bool] = None


class InspectPdfTypeResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    filename: Optional[str] = None
    size_bytes: Optional[int] = Field(default=None, ge=0)
    is_slide: bool = False

    slide_ratio: float = Field(default=0.0, ge=0, le=1.0)

    n_pages_total: int = Field(default=0, ge=0)
    n_pages_scanned: int = Field(default=0, ge=0)

    mean_aspect_ratio: float = Field(default=0.0, ge=0.0)
    mean_words_per_page: float = Field(default=0.0, ge=0.0)
    mean_drawing_per_page: float = Field(default=0.0, ge=0.0)

    error: Optional[str] = None
    pages: List[PageMeta] = Field(default_factory=list)
    

class CourseCreatePayload(BaseModel):
    """
    Payload metier du cours.
    Les fichiers (pdf/cover) seront geres au controller.
    """

    ue_code: str = Field(..., min_length=1, max_length=50)
    code: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=255)
    slug: Optional[str] = Field(default=None, max_length=255)

    description: Optional[str] = None
    description_short: Optional[str] = Field(default=None, max_length=500)

    semester_no: Optional[int] = Field(default=None, ge=1, le=6)
    year_no: Optional[int] = Field(default=None, ge=1, le=3)
    ects: Optional[Decimal] = Field(default=None, ge=0, le=60)
    order_no: int = Field(default=0, ge=0)

    doc_mode: CourseDocMode = "CLASSIC"
    status: CourseStatus = "DRAFT"
    is_active: bool = True

    version_label: str = Field(default="v1.0", min_length=1, max_length=50)
    source_type: SourceType = "UPLOAD"
    source_role: CourseSourceRole = "PRIMARY"
    images_policy: ImagesPolicy = "AUTO"
    language: Optional[str] = Field(default="fr", max_length=10)

    create_sections: bool = False

    tag_ids: List[int] = Field(default_factory=list)
    new_tags: List[str] = Field(default_factory=list)

    @field_validator("ue_code", "code", "title", "version_label", mode="before")
    @classmethod
    def strip_required_strings(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
        return value

    @field_validator("slug", "description", "description_short", "language", mode="before")
    @classmethod
    def strip_optional_strings(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("new_tags")
    @classmethod
    def normalize_new_tags(cls, value: List[str]) -> List[str]:
        cleaned: List[str] = []
        seen = set()

        for item in value:
            tag = item.strip()
            if not tag:
                continue
            key = tag.lower()
            if key in seen:
                continue
            seen.add(key)
            cleaned.append(tag)

        return cleaned

    @field_validator("tag_ids")
    @classmethod
    def unique_tag_ids(cls, value: List[int]) -> List[int]:
        return list(dict.fromkeys(value))


class CourseCreateResult(BaseModel):
    """
    Reponse retournee apres creation.
    """

    model_config = ConfigDict(from_attributes=True)

    ok: bool = True

    course_id: int
    ue_id: int
    source_id: int
    version_id: int

    cover_asset_id: Optional[int] = None
    manual_images_count: int = 0
    doc_mode: CourseDocMode
    status: CourseStatus

    created_sections_count: int = 0
    attached_tag_ids: List[int] = Field(default_factory=list)
    created_tag_labels: List[str] = Field(default_factory=list)

    pdf_pages: Optional[int] = None
    source_checksum_md5: Optional[str] = None


class CourseListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ue_id: int
    ue_code: Optional[str] = None

    code: str
    slug: Optional[str] = None
    title: str
    description_short: Optional[str] = None

    semester_no: Optional[int] = None
    year_no: Optional[int] = None
    ects: Optional[Decimal] = None
    order_no: int

    doc_mode: CourseDocMode
    status: CourseStatus
    is_active: bool

    cover_asset_id: Optional[int] = None
    cover_url: Optional[str] = None

    tags: List[str] = Field(default_factory=list)

    created_at: datetime
    updated_at: datetime


class CourseListResponse(BaseModel):
    items: List[CourseListItem]
    total: int
    page: int = 1
    page_size: int = 20


class CourseSourceInfo(BaseModel):
    id: int
    title: str
    source_type: SourceType
    role: CourseSourceRole
    doc_mode: str
    mime_type: str
    storage_key: Optional[str] = None
    external_url: Optional[str] = None
    page_count: Optional[int] = None
    checksum_md5: Optional[str] = None
    created_at: datetime


class CourseVersionInfo(BaseModel):
    id: int
    version_no: int
    version_label: str
    status: CourseStatus
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class CourseSectionInfo(BaseModel):
    id: int
    parent_id: Optional[int] = None
    position: int
    title: str
    content_md: Optional[str] = None
    section_type: str
    pedagogical_objectives: Optional[str] = None
    estimated_minutes: Optional[int] = None
    difficulty: Optional[int] = None
    source_page_start: Optional[int] = None
    source_page_end: Optional[int] = None
    generation_mode: str = "MANUAL"


class CourseTagInfo(BaseModel):
    id: int
    label: str
    slug: Optional[str] = None


class CourseDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ue_id: int
    ue_code: Optional[str] = None
    ue_title: Optional[str] = None

    code: str
    slug: Optional[str] = None
    title: str
    description: Optional[str] = None
    description_short: Optional[str] = None

    semester_no: Optional[int] = None
    year_no: Optional[int] = None
    ects: Optional[Decimal] = None
    order_no: int

    doc_mode: CourseDocMode
    status: CourseStatus
    is_active: bool

    cover_asset_id: Optional[int] = None
    cover_url: Optional[str] = None

    created_by: Optional[int] = None
    published_version_id: Optional[int] = None

    tags: List[CourseTagInfo] = Field(default_factory=list)
    versions: List[CourseVersionInfo] = Field(default_factory=list)
    sources: List[CourseSourceInfo] = Field(default_factory=list)
    sections: List[CourseSectionInfo] = Field(default_factory=list)

    created_at: datetime
    updated_at: datetime

@dataclass
class ManualSlideMediaInput:
    page_no: int
    index: int
    field_name: str
    filename: Optional[str]
    content_type: Optional[str]
    data: bytes

class CourseCoverUploadResponse(BaseModel):
    ok: bool = True
    course_id: int
    cover_asset_id: int
    cover_url: Optional[str] = None

class CourseSectionCreatePayload(BaseModel):
    version_id: int
    parent_id: Optional[int] = None
    position: int = Field(..., ge=0)
    title: str = Field(..., min_length=1, max_length=255)
    content_md: Optional[str] = None
    section_type: str = Field(default="CONTENT")
    pedagogical_objectives: Optional[str] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0)
    difficulty: Optional[int] = Field(default=None, ge=1, le=5)


class CourseSectionResponse(BaseModel):
    id: int
    parent_id: Optional[int] = None
    position: int
    title: str
    content_md: Optional[str] = None
    section_type: str
    pedagogical_objectives: Optional[str] = None
    estimated_minutes: Optional[int] = None
    difficulty: Optional[int] = None
    source_page_start: Optional[int] = None
    source_page_end: Optional[int] = None
    generation_mode: str = "MANUAL"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CourseSectionCreateResult(BaseModel):
    ok: bool = True
    course_id: int
    version_id: int
    section_id: int


class CourseSectionsListResponse(BaseModel):
    course_id: int
    version_id: Optional[int] = None
    items: List[CourseSectionResponse]

class CourseDeleteResponse(BaseModel):
    ok: bool = True
    deleted: bool
    course_id: int


class CourseTagItem(BaseModel):
    id: int
    label: str
    slug: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None


class CourseTagsListResponse(BaseModel):
    items: List[CourseTagItem]
    total: int


class SourcePageItem(BaseModel):
    id: int
    source_id: int
    page_no: int
    text: Optional[str] = None
    ocr_text: Optional[str] = None
    word_count: Optional[int] = None
    is_title_page: Optional[bool] = False
    layout_type: Optional[str] = None
    aspect_ratio: Optional[float] = None
    created_at: Optional[datetime] = None


class SourcePagesListResponse(BaseModel):
    source_id: int
    items: List[SourcePageItem]
    total: int


class SourceMediaItem(BaseModel):
    id: int
    source_id: int
    page_no: int
    kind: str
    mime_type: str
    storage_key: Optional[str] = None
    checksum_md5: Optional[str] = None
    bbox: Optional[dict] = None
    width_px: Optional[int] = None
    height_px: Optional[int] = None
    caption: Optional[str] = None
    created_at: Optional[datetime] = None


class SourceMediaListResponse(BaseModel):
    source_id: int
    items: List[SourceMediaItem]
    total: int


class CourseDraftListItem(BaseModel):
    id: int
    ue_id: int
    ue_code: Optional[str] = None
    code: str
    slug: Optional[str] = None
    title: str
    description_short: Optional[str] = None
    semester_no: Optional[int] = None
    year_no: Optional[int] = None
    ects: Optional[float] = None
    doc_mode: str
    status: str
    is_active: bool
    cover_asset_id: Optional[int] = None
    cover_url: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class CourseDraftListResponse(BaseModel):
    items: List[CourseDraftListItem]
    total: int
    page: int = 1
    page_size: int = 20


class CourseDraftPublishResult(BaseModel):
    ok: bool = True
    course_id: int
    version_id: int
    previous_status: str
    new_status: str = "PUBLISHED"


class CourseDraftUpdatePayload(BaseModel):
    ue_code: Optional[str] = None
    code: Optional[str] = None
    slug: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    description_short: Optional[str] = None
    semester_no: Optional[int] = Field(default=None, ge=1, le=6)
    year_no: Optional[int] = Field(default=None, ge=1, le=3)
    ects: Optional[float] = Field(default=None, ge=0, le=60)
    order_no: Optional[int] = Field(default=None, ge=0)
    doc_mode: Optional[str] = None
    is_active: Optional[bool] = None
    tag_ids: Optional[List[int]] = None
    new_tags: Optional[List[str]] = None

class DigitizationJobItem(BaseModel):
    id: int
    source_id: int
    course_id: Optional[int] = None
    status: str
    step_results: dict
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    done_at: Optional[datetime] = None
    created_at: datetime

class ExtractionPage(BaseModel):
    page_no: int
    text: Optional[str]
    ocr_text: Optional[str]
    word_count: int
    is_title_page: bool
    layout_type: str   
    aspect_ratio: float
    image_count: int 

class ExtractionMedia(BaseModel): 
    page_no: int
    index: int         
    kind: str           
    mime_type: str
    data: bytes
    checksum_md5: str
    width_px: Optional[int]
    height_px: Optional[int]
    bbox: Optional[Dict[str, Any]]
    caption: Optional[str]


class DetectedHeading(BaseModel):
    page_no: int
    heading_text: str
    heading_level: int  # 1, 2, 3
    confidence: float   # 0.0 → 1.0
 
 

class DocumentMetadata(BaseModel):
    author: Optional[str] = None
    institution: Optional[str] = None
    academic_year: Optional[str] = None
 
 

class PdfAnalysisResult:
    pages: List[ExtractionPage] = field(default_factory=list)
    media: List[ExtractionMedia] = field(default_factory=list)
    headings: List[DetectedHeading] = field(default_factory=list)
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    page_count: int = 0
    checksum_md5: str = ""
    is_slide_document: bool = False
    slide_ratio: float = 0.0