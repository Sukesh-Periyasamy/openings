"""Pydantic models for the Global Admission Intelligence Platform.

Defines all request/response models matching the MongoDB document schemas
for universities, programs, updates, feed, snapshots, and extraction_logs collections.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class AdmissionStatus(str, Enum):
    """Current state of a program's application window."""

    OPEN = "OPEN"
    CLOSED = "CLOSED"
    UPCOMING = "UPCOMING"
    EXTENDED = "EXTENDED"


class DateFields(BaseModel):
    """Application timeline dates in YYYY-MM-DD format."""

    application_open_date: Optional[str] = None
    application_deadline: Optional[str] = None
    decision_date: Optional[str] = None


class Requirements(BaseModel):
    """Admission requirements for a program."""

    ielts_required: Optional[bool] = None
    ielts_score: Optional[float] = None
    toefl_required: Optional[bool] = None
    toefl_score: Optional[int] = None
    gre_required: Optional[bool] = None
    minimum_gpa: Optional[float] = None
    lor_count: Optional[int] = None
    sop_required: Optional[bool] = None
    work_experience_required: Optional[bool] = None


class Fee(BaseModel):
    """A monetary fee with amount and currency."""

    amount: Optional[float] = None
    currency: Optional[str] = None


class Finance(BaseModel):
    """Financial information for a program."""

    application_fee: Optional[Fee] = None
    tuition_fee: Optional[Fee] = None


class Links(BaseModel):
    """Relevant URLs for a program."""

    program_page: Optional[str] = None
    admission_page: Optional[str] = None
    apply_link: Optional[str] = None


class SourceEvidence(BaseModel):
    """Provenance metadata for a single extracted field value."""

    value: Any = None
    source_text: Optional[str] = None
    source_url: Optional[str] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class SourceEvidenceMap(BaseModel):
    """Source evidence for each extractable field in a program record."""

    ielts_score: Optional[SourceEvidence] = None
    toefl_score: Optional[SourceEvidence] = None
    gre_required: Optional[SourceEvidence] = None
    minimum_gpa: Optional[SourceEvidence] = None
    application_fee: Optional[SourceEvidence] = None
    tuition_fee: Optional[SourceEvidence] = None
    application_deadline: Optional[SourceEvidence] = None
    application_open_date: Optional[SourceEvidence] = None
    admission_status: Optional[SourceEvidence] = None


class Verification(BaseModel):
    """Manual verification metadata for a program record."""

    verified: bool = False
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class Snapshot(BaseModel):
    """A stored copy of a scraped page with raw HTML and markdown conversion."""

    id: str = Field(alias="_id")
    url: str
    content_hash: str
    raw_html: str
    markdown: str
    scraped_at: datetime

    model_config = {"populate_by_name": True}


class ExtractionLog(BaseModel):
    """A record of a single LLM extraction attempt."""

    id: str = Field(alias="_id")
    url: str
    prompt: str
    response: Optional[str] = None
    error: Optional[str] = None
    error_type: Optional[str] = None
    execution_time_ms: float
    extraction_version: str
    timestamp: datetime

    model_config = {"populate_by_name": True}


class ProgramRecord(BaseModel):
    """A structured record representing a single academic program's admission information."""

    id: str = Field(alias="_id")
    university_id: str
    university_name: str
    program_name: str
    degree_type: Optional[str] = None
    department: Optional[str] = None
    admission_status: AdmissionStatus
    intake: Optional[str] = None
    dates: DateFields = Field(default_factory=DateFields)
    requirements: Requirements = Field(default_factory=Requirements)
    finance: Finance = Field(default_factory=Finance)
    links: Links = Field(default_factory=Links)
    source_evidence: Optional[SourceEvidenceMap] = None
    verification: Verification = Field(default_factory=Verification)
    extraction_version: Optional[str] = None
    content_hash: Optional[str] = None
    source_url: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class University(BaseModel):
    """A monitored university record."""

    id: str = Field(alias="_id")
    name: str
    short_name: str
    country: str
    city: str
    website: str
    admission_urls: list[str] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class UpdateRecord(BaseModel):
    """A record tracking a change detected in a program's data."""

    id: str = Field(alias="_id")
    program_id: str
    university_name: str
    program_name: str
    change_type: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    timestamp: datetime

    model_config = {"populate_by_name": True}


class FeedItem(BaseModel):
    """A feed entry for newly opened admissions or deadline updates."""

    id: str = Field(alias="_id")
    program_id: str
    university_name: str
    program_name: str
    event_type: str
    title: str
    details: dict = Field(default_factory=dict)
    created_at: datetime
    expires_at: datetime

    model_config = {"populate_by_name": True}
