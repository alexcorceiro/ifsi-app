
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class UEBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

    program_id: int = Field(..., ge=1)
    year_no: int = Field(..., ge=1, le=3)
    semester_no: int = Field(..., ge=1, le=6)

    ects: Optional[float] = Field(default=None, ge=0, le=60)
    order_no: int = Field(default=0, ge=0)
    is_active: bool = True


class UECreatePayload(UEBase):
    pass


class UEUpdatePayload(BaseModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=50)
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None

    program_id: Optional[int] = Field(default=None, ge=1)
    year_no: Optional[int] = Field(default=None, ge=1, le=3)
    semester_no: Optional[int] = Field(default=None, ge=1, le=6)

    ects: Optional[float] = Field(default=None, ge=0, le=60)
    order_no: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class UEItem(BaseModel):
    id: int
    program_id: int
    code: str
    title: str
    description: Optional[str] = None
    year_no: int
    semester_no: int
    ects: Optional[float] = None
    order_no: int
    is_active: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class UECreateResult(UEItem):
    ok: bool = True


class UEListResponse(BaseModel):
    items: List[UEItem]
    total: int
    page: int
    page_size: int


class UEDetailResponse(UEItem):
    courses_count: int = 0


class UEDeleteResult(BaseModel):
    ok: bool = True
    id: int