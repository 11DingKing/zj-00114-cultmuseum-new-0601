from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime


class ArtifactCreate(BaseModel):
    name: str
    era: str
    excavation_site: str
    material: str
    grade: str
    storage_room: str
    status: str = "在库"
    light_sensitivity: str = "低"
    source: str = "馆藏"
    loan_return_date: Optional[date] = None
    max_display_days: Optional[int] = None


class ArtifactUpdate(BaseModel):
    name: Optional[str] = None
    era: Optional[str] = None
    excavation_site: Optional[str] = None
    material: Optional[str] = None
    grade: Optional[str] = None
    storage_room: Optional[str] = None
    status: Optional[str] = None
    light_sensitivity: Optional[str] = None
    source: Optional[str] = None
    loan_return_date: Optional[date] = None
    max_display_days: Optional[int] = None


class ArtifactOut(BaseModel):
    id: int
    name: str
    era: str
    excavation_site: str
    material: str
    grade: str
    storage_room: str
    status: str
    light_sensitivity: str
    source: str
    loan_return_date: Optional[date] = None
    max_display_days: Optional[int] = None

    model_config = {"from_attributes": True}


class ExhibitionCreate(BaseModel):
    title: str
    theme: str
    narrative_line: str
    start_date: date
    end_date: date
    level: str = "B级"


class ExhibitionUpdate(BaseModel):
    title: Optional[str] = None
    theme: Optional[str] = None
    narrative_line: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[str] = None
    level: Optional[str] = None


class ExhibitionOut(BaseModel):
    id: int
    title: str
    theme: str
    narrative_line: str
    start_date: date
    end_date: date
    status: str
    level: str

    model_config = {"from_attributes": True}


class ZoneCreate(BaseModel):
    name: str
    sequence_order: int
    light_level: str = "中等"


class ZoneOut(BaseModel):
    id: int
    exhibition_id: int
    name: str
    sequence_order: int
    light_level: str

    model_config = {"from_attributes": True}


class PlacementCreate(BaseModel):
    artifact_id: int
    position_code: str
    placed_date: date
    removed_date: Optional[date] = None


class PlacementOut(BaseModel):
    id: int
    zone_id: int
    artifact_id: int
    position_code: str
    is_active: bool
    placed_date: date
    removed_date: Optional[date] = None

    model_config = {"from_attributes": True}


class PlacementWithDetails(BaseModel):
    id: int
    zone_id: int
    zone_name: str
    artifact_id: int
    artifact_name: str
    artifact_grade: str
    position_code: str
    is_active: bool
    placed_date: date
    removed_date: Optional[date] = None

    model_config = {"from_attributes": True}


class ValidationError(BaseModel):
    rule: str
    message: str


class ValidationResult(BaseModel):
    valid: bool
    errors: List[ValidationError] = []


class GradeCountStat(BaseModel):
    grade: str
    count: int


class ZoneDensityStat(BaseModel):
    zone_id: int
    zone_name: str
    exhibition_title: str
    artifact_count: int


class LoanFrequencyStat(BaseModel):
    artifact_id: int
    artifact_name: str
    loan_count: int


class ConflictExhibitionInfo(BaseModel):
    exhibition_id: int
    exhibition_title: str
    exhibition_level: str
    start_date: date
    end_date: date
    zone_name: Optional[str] = None
    position_code: Optional[str] = None
    placement_id: Optional[int] = None


class ConflictArtifactInfo(BaseModel):
    artifact_id: int
    artifact_name: str
    artifact_grade: str


class ScheduleConflictOut(BaseModel):
    conflict_id: int
    artifact: ConflictArtifactInfo
    exhibition_a: ConflictExhibitionInfo
    exhibition_b: ConflictExhibitionInfo
    conflict_start_date: date
    conflict_end_date: date
    status: str
    resolution: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class CoordinationSuggestionItem(BaseModel):
    priority_exhibition: ConflictExhibitionInfo
    other_exhibition: ConflictExhibitionInfo
    artifact: ConflictArtifactInfo
    conflict_days: int
    suggested_action: str
    reason: str


class CoordinationSuggestionResponse(BaseModel):
    total_conflicts: int
    suggestions: List[CoordinationSuggestionItem]


class ScheduleTransferRequest(BaseModel):
    artifact_id: int
    from_exhibition_id: int
    to_exhibition_id: int
    to_zone_id: int
    to_position_code: str
    new_start_date: date
    new_end_date: Optional[date] = None
    transfer_reason: Optional[str] = None
    operator: Optional[str] = None


class ScheduleTransferOut(BaseModel):
    id: int
    artifact_id: int
    artifact_name: str
    from_exhibition_id: int
    from_exhibition_title: str
    to_exhibition_id: int
    to_exhibition_title: str
    from_zone_name: Optional[str] = None
    to_zone_name: Optional[str] = None
    original_start_date: date
    original_end_date: date
    new_start_date: date
    new_end_date: date
    transfer_reason: Optional[str] = None
    operator: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CrossExhibitionLoanStat(BaseModel):
    artifact_id: int
    artifact_name: str
    artifact_grade: str
    total_loan_count: int
    cross_exhibition_count: int
    involved_exhibitions: List[str]
    last_loan_date: Optional[date] = None


class ConflictResolutionRequest(BaseModel):
    resolution: str
    status: str = "已协调"
