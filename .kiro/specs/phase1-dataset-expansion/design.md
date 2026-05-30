# Design Document: Phase 1 Dataset Expansion

## Overview

Phase 1 transforms the Global Admission Intelligence Platform from a 5-university prototype into a 10-university production-quality dataset. The core changes are:

1. **Dataset expansion** — Add 5 new universities (IIT Madras, University of Leeds, Arizona State University, UT Dallas, Northeastern University) with 2-3 curated program URLs each.
2. **Source evidence** — Attach provenance metadata (source_text, source_url, confidence_score) to every extracted field so users can verify data origin.
3. **Verification tracking** — Add manual verification metadata (verified, verified_by, verified_at, overall_confidence) to program records.
4. **Page snapshots** — Store raw HTML + markdown conversions in a `snapshots` collection for re-extraction without re-scraping.
5. **Extraction logging** — Store every LLM extraction attempt (prompt, response, errors, timing) in an `extraction_logs` collection.
6. **Markdown-based LLM extraction** — Replace the regex-first pipeline with HTML→Markdown→LLM as the primary extraction method.
7. **Accuracy validation tooling** — Compare extracted data against ground truth to measure per-field and overall accuracy (target: 90%+).

### Key Design Decisions

1. **Markdown over plain text for LLM input** — Markdown preserves document structure (headings, tables, lists) that plain text loses, improving LLM extraction accuracy on complex university pages.
2. **LLM-primary over regex-primary** — Real university pages are too varied for regex patterns. LLM handles structural diversity; regex is removed as primary method.
3. **Source evidence at field level** — Each field carries its own provenance rather than a single record-level source, enabling per-field trust assessment.
4. **Snapshot deduplication by content hash** — Avoids storing duplicate snapshots when page content hasn't changed between scrapes.
5. **Separation of extraction logs from snapshots** — Snapshots capture page state; extraction logs capture LLM interaction. Different retention and query patterns justify separate collections.

## Architecture

```mermaid
graph TD
    subgraph "Phase 1 Extraction Pipeline"
        SEED[universities.json<br/>10 universities, 20-30 URLs] --> SCHEDULER[Scheduler / CLI Trigger]
        SCHEDULER --> PLAYWRIGHT[Playwright Fetcher]
        PLAYWRIGHT --> SNAPSHOT[Snapshot Storage]
        SNAPSHOT --> MARKDOWN[Markdown Converter]
        MARKDOWN --> LLM[LLM Extractor<br/>with Source Evidence]
        LLM --> VALIDATE[Field Validator<br/>with Error Logging]
        VALIDATE --> STORE[MongoDB Writer]
    end

    subgraph "New Collections"
        SNAPSHOTS_COL[(snapshots)]
        EXTRACTION_LOGS_COL[(extraction_logs)]
    end

    subgraph "Existing Collections"
        PROGRAMS[(programs<br/>+ source_evidence<br/>+ verification<br/>+ extraction_version)]
        UNIVERSITIES[(universities)]
        UPDATES[(updates)]
        FEEDCOL[(feed)]
    end

    subgraph "Accuracy Tooling"
        GROUND_TRUTH[Ground Truth JSON] --> ACCURACY[Accuracy Validator]
        PROGRAMS --> ACCURACY
        ACCURACY --> REPORT[Accuracy Report]
    end

    SNAPSHOT --> SNAPSHOTS_COL
    LLM --> EXTRACTION_LOGS_COL
    STORE --> PROGRAMS
    STORE --> UPDATES
    STORE --> FEEDCOL
```

### Pipeline Flow (Sequence)

```mermaid
sequenceDiagram
    participant CLI as CLI/Scheduler
    participant PW as Playwright Fetcher
    participant SS as Snapshot Storage
    participant MC as Markdown Converter
    participant LLM as LLM Extractor
    participant VAL as Field Validator
    participant DB as MongoDB

    CLI->>PW: fetch_page(url)
    PW-->>CLI: raw HTML
    CLI->>SS: store_snapshot(url, html)
    SS->>DB: Check content_hash exists
    DB-->>SS: exists/not exists
    SS->>DB: Insert snapshot (if new hash)
    SS-->>CLI: snapshot_id, markdown
    CLI->>MC: convert_to_markdown(html)
    MC-->>CLI: markdown text
    CLI->>LLM: extract_with_llm(markdown, config)
    LLM->>DB: Store extraction_log
    LLM-->>CLI: extracted data + source_evidence
    CLI->>VAL: validate_program_record(extracted)
    VAL-->>CLI: validated record + validation_errors
    CLI->>DB: Upsert program record
```

## Components and Interfaces

### New Modules

| Module | Location | Responsibility |
|--------|----------|---------------|
| `markdown_converter.py` | `backend/scraper/` | Converts raw HTML to clean markdown, removing nav/footer/boilerplate |
| `snapshot_storage.py` | `backend/scraper/` | Stores and retrieves page snapshots with deduplication |
| `extraction_logger.py` | `backend/scraper/` | Logs every LLM extraction attempt with prompt, response, timing |
| `accuracy_validator.py` | `backend/scripts/` | Compares extracted records against ground truth, generates reports |

### Modified Modules

| Module | Changes |
|--------|---------|
| `pipeline.py` | New execution order: fetch → snapshot → markdown → LLM → validate → store. Remove regex-first logic. |
| `extractor_llm.py` | Updated prompt requesting source_evidence per field. Accepts markdown input instead of plain text. |
| `validator.py` | Enhanced to log validation errors with field name, invalid value, and expected range. Returns validation error list. |
| `schemas.py` | Extended ProgramRecord with source_evidence, verification fields, extraction_version. New Snapshot and ExtractionLog models. |
| `universities.json` | Expanded from 5 to 10 universities with 2-3 URLs each. |

### Interface Definitions

```python
# backend/scraper/markdown_converter.py
def convert_to_markdown(html: str) -> str:
    """Convert raw HTML to clean markdown text.
    
    Removes navigation, footers, sidebars, and boilerplate.
    Preserves headings, lists, tables, and links.
    
    Args:
        html: Raw HTML string from Playwright fetch.
    
    Returns:
        Clean markdown string suitable for LLM extraction.
    """

# backend/scraper/snapshot_storage.py
from datetime import datetime
from typing import Optional

async def store_snapshot(
    url: str,
    raw_html: str,
    markdown: str,
    db,
) -> Optional[str]:
    """Store a page snapshot if content has changed.
    
    Computes SHA-256 of raw_html. If hash matches the most recent
    snapshot for this URL, skips storage and returns None.
    Otherwise, inserts a new snapshot document.
    
    Args:
        url: The page URL.
        raw_html: The raw HTML content.
        markdown: The markdown conversion.
        db: Motor database instance.
    
    Returns:
        The inserted snapshot _id as string, or None if deduplicated.
    """

async def get_latest_snapshot(url: str, db) -> Optional[dict]:
    """Retrieve the most recent snapshot for a URL.
    
    Args:
        url: The page URL.
        db: Motor database instance.
    
    Returns:
        The snapshot document dict, or None if no snapshot exists.
    """

```python
# backend/scraper/extraction_logger.py
from typing import Optional

async def log_extraction(
    url: str,
    prompt: str,
    response: Optional[str],
    error: Optional[str],
    error_type: Optional[str],
    execution_time_ms: float,
    extraction_version: str,
    db,
) -> str:
    """Log an LLM extraction attempt.
    
    Always called after an LLM request, whether successful or failed.
    
    Args:
        url: The source page URL.
        prompt: The full prompt sent to the LLM.
        response: The raw LLM response JSON string (None if failed before response).
        error: Error message if extraction failed, None otherwise.
        error_type: Error classification (e.g., "timeout", "parse_error", "api_error").
        execution_time_ms: Time taken for the LLM call in milliseconds.
        extraction_version: Version identifier (e.g., "v1.0").
        db: Motor database instance.
    
    Returns:
        The inserted extraction_log _id as string.
    """

# backend/scripts/accuracy_validator.py
from typing import Any

def compare_records(
    extracted: dict,
    ground_truth: dict,
    fields: list[str],
) -> dict:
    """Compare extracted record against ground truth for specified fields.
    
    Args:
        extracted: The extracted program record dict.
        ground_truth: The manually verified ground truth dict.
        fields: List of field paths to compare (e.g., ["requirements.ielts_score"]).
    
    Returns:
        Dict with keys: matches (list), mismatches (list of {field, expected, actual}),
        field_accuracy (dict of field -> bool), overall_match_ratio (float).
    """

def generate_accuracy_report(
    comparisons: list[dict],
    target_accuracy: float = 0.9,
) -> dict:
    """Generate an accuracy report from a list of record comparisons.
    
    Args:
        comparisons: List of compare_records() results.
        target_accuracy: The accuracy threshold (default 0.9).
    
    Returns:
        Dict with: per_field_accuracy (dict), overall_accuracy (float),
        below_target (bool), lowest_accuracy_fields (list),
        incorrect_extractions (list of {field, expected, actual, url}).
    """
```

### Updated LLM Extraction Prompt

The extraction prompt is updated to:
1. Accept markdown input (not plain text)
2. Request source_evidence for each extracted field
3. Include extraction_version metadata

```python
# backend/scraper/extractor_llm.py (updated prompt)
EXTRACTION_PROMPT_V1 = """\
You are a data extraction assistant. Extract structured admission information 
from the following university page content (in markdown format).

University context:
- Name: {university_name}
- Short name: {short_name}
- Country: {country}
- City: {city}
- Website: {website}

For EACH field you extract, provide:
- "value": the extracted value
- "source_text": the EXACT text from the markdown that supports this value
- "confidence": a score from 0 to 1 indicating your certainty

If you cannot find a field, set value to null, source_text to null, and confidence to 0.

Return a JSON object with this structure:
{{
  "program_name": {{"value": "<string>", "source_text": "<exact quote>", "confidence": <float>}},
  "degree_type": {{"value": "<string or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "department": {{"value": "<string or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "admission_status": {{"value": "<OPEN|CLOSED|UPCOMING|EXTENDED or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "intake": {{"value": "<string or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
  "dates": {{
    "application_open_date": {{"value": "<YYYY-MM-DD or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "application_deadline": {{"value": "<YYYY-MM-DD or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "decision_date": {{"value": "<YYYY-MM-DD or null>", "source_text": "<exact quote or null>", "confidence": <float>}}
  }},
  "requirements": {{
    "ielts_score": {{"value": "<float or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "toefl_score": {{"value": "<int or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "gre_required": {{"value": "<bool or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "minimum_gpa": {{"value": "<float or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "lor_count": {{"value": "<int or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "sop_required": {{"value": "<bool or null>", "source_text": "<exact quote or null>", "confidence": <float>}},
    "work_experience_required": {{"value": "<bool or null>", "source_text": "<exact quote or null>", "confidence": <float>}}
  }},
  "finance": {{
    "application_fee": {{"value": {{"amount": <float>, "currency": "<str>"}}, "source_text": "<exact quote or null>", "confidence": <float>}},
    "tuition_fee": {{"value": {{"amount": <float>, "currency": "<str>"}}, "source_text": "<exact quote or null>", "confidence": <float>}}
  }},
  "links": {{
    "program_page": {{"value": "<URL or null>", "source_text": null, "confidence": <float>}},
    "admission_page": {{"value": "<URL or null>", "source_text": null, "confidence": <float>}},
    "apply_link": {{"value": "<URL or null>", "source_text": null, "confidence": <float>}}
  }}
}}

Respond with ONLY the JSON object, no additional text or markdown formatting.

Page content (markdown):
{markdown_text}
"""
```

## Data Models

### Updated `programs` Collection Document

```json
{
  "_id": "ObjectId",
  "university_id": "ObjectId (ref: universities)",
  "university_name": "Technical University of Munich",
  "program_name": "M.Sc. Computer Science",
  "degree_type": "Masters",
  "department": "Informatics",
  "admission_status": "OPEN",
  "intake": "Winter 2025",
  "dates": {
    "application_open_date": "2024-11-01",
    "application_deadline": "2025-01-15",
    "decision_date": "2025-03-01"
  },
  "requirements": {
    "ielts_required": true,
    "ielts_score": 6.5,
    "toefl_required": true,
    "toefl_score": 88,
    "gre_required": false,
    "minimum_gpa": 3.0,
    "lor_count": 2,
    "sop_required": true,
    "work_experience_required": false
  },
  "finance": {
    "application_fee": { "amount": 0, "currency": "EUR" },
    "tuition_fee": { "amount": 300, "currency": "EUR" }
  },
  "links": {
    "program_page": "https://www.tum.de/...",
    "admission_page": "https://www.tum.de/...",
    "apply_link": "https://campus.tum.de/apply"
  },
  "source_evidence": {
    "ielts_score": {
      "value": 6.5,
      "source_text": "Minimum IELTS score of 6.5 required",
      "source_url": "https://www.tum.de/en/studies/application",
      "confidence": 0.95
    },
    "toefl_score": {
      "value": 88,
      "source_text": "TOEFL iBT minimum 88 points",
      "source_url": "https://www.tum.de/en/studies/application",
      "confidence": 0.92
    },
    "application_deadline": {
      "value": "2025-01-15",
      "source_text": "Application deadline: January 15, 2025",
      "source_url": "https://www.tum.de/en/studies/application",
      "confidence": 0.98
    }
  },
  "verification": {
    "verified": false,
    "verified_by": null,
    "verified_at": null,
    "overall_confidence": 0.87
  },
  "extraction_version": "v1.0",
  "content_hash": "a3f2b8c1...",
  "source_url": "https://www.tum.de/en/studies/application",
  "last_checked_at": "2024-01-15T12:00:00Z",
  "last_updated_at": "2024-01-15T10:00:00Z",
  "created_at": "2024-01-15T10:00:00Z"
}
```

### New `snapshots` Collection Document

```json
{
  "_id": "ObjectId",
  "url": "https://www.tum.de/en/studies/application",
  "content_hash": "sha256-hex-digest-of-raw-html",
  "raw_html": "<!DOCTYPE html><html>...</html>",
  "markdown": "# Application\n\n## Requirements\n\n...",
  "scraped_at": "2024-01-15T12:00:00Z"
}
```

**Indexes:**
- `{ url: 1, scraped_at: -1 }` — Efficient lookup of latest snapshot per URL
- No TTL index (retained indefinitely)

### New `extraction_logs` Collection Document

```json
{
  "_id": "ObjectId",
  "url": "https://www.tum.de/en/studies/application",
  "prompt": "You are a data extraction assistant...",
  "response": "{\"program_name\": {\"value\": \"M.Sc. Computer Science\", ...}}",
  "error": null,
  "error_type": null,
  "execution_time_ms": 2340,
  "extraction_version": "v1.0",
  "timestamp": "2024-01-15T12:00:05Z"
}
```

**Indexes:**
- `{ url: 1, timestamp: -1 }` — Chronological log retrieval per URL
- No TTL index (retained indefinitely)

### Updated Pydantic Models

```python
# backend/api/models/schemas.py (new and modified models)

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class SourceEvidence(BaseModel):
    """Provenance metadata for a single extracted field."""
    value: Any = None
    source_text: Optional[str] = None
    source_url: Optional[str] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class SourceEvidenceMap(BaseModel):
    """Source evidence for all extractable fields."""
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


class ProgramRecord(BaseModel):
    """Extended program record with source evidence and verification."""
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
    # New Phase 1 fields
    source_evidence: Optional[SourceEvidenceMap] = None
    verification: Verification = Field(default_factory=Verification)
    extraction_version: Optional[str] = None
    # Existing fields
    content_hash: Optional[str] = None
    source_url: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class Snapshot(BaseModel):
    """A stored page snapshot document."""
    id: str = Field(alias="_id")
    url: str
    content_hash: str
    raw_html: str
    markdown: str
    scraped_at: datetime

    model_config = {"populate_by_name": True}


class ExtractionLog(BaseModel):
    """A logged LLM extraction attempt."""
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
```

### Accuracy Validation Data Model

```python
# Ground truth file format: backend/data/ground_truth.json
[
  {
    "url": "https://www.tum.de/en/studies/application",
    "university_name": "Technical University of Munich",
    "program_name": "M.Sc. Computer Science",
    "fields": {
      "program_name": "M.Sc. Computer Science",
      "degree_type": "Masters",
      "ielts_score": 6.5,
      "toefl_score": 88,
      "gre_required": false,
      "minimum_gpa": 3.0,
      "tuition_fee": 300,
      "application_fee": 0,
      "application_deadline": "2025-01-15",
      "application_open_date": "2024-11-01"
    }
  }
]

# Accuracy report output structure
{
  "per_field_accuracy": {
    "program_name": 0.95,
    "degree_type": 0.90,
    "ielts_score": 0.85,
    "toefl_score": 0.88,
    "gre_required": 0.92,
    "minimum_gpa": 0.80,
    "tuition_fee": 0.75,
    "application_fee": 0.70,
    "application_deadline": 0.90,
    "application_open_date": 0.85
  },
  "overall_accuracy": 0.86,
  "below_target": true,
  "target_accuracy": 0.90,
  "lowest_accuracy_fields": ["application_fee", "tuition_fee", "minimum_gpa"],
  "total_records": 20,
  "total_fields_checked": 200,
  "total_correct": 172,
  "incorrect_extractions": [
    {
      "url": "https://...",
      "field": "tuition_fee",
      "expected": 300,
      "actual": 3000
    }
  ]
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Source evidence completeness and validity

*For any* successful LLM extraction result, every extractable field (ielts_score, toefl_score, gre_required, minimum_gpa, application_fee, tuition_fee, application_deadline, application_open_date, admission_status) SHALL have a corresponding source_evidence entry containing a value, a source_text (string or null), a source_url (string), and a confidence score that is a float in the range [0, 1].

**Validates: Requirements 2.1, 2.2**

### Property 2: Snapshot deduplication by content hash

*For any* URL and HTML content, if a snapshot already exists for that URL with the same SHA-256 content hash, calling store_snapshot SHALL NOT create a new snapshot document, and the total snapshot count for that URL SHALL remain unchanged.

**Validates: Requirements 4.3**

### Property 3: Snapshot document completeness

*For any* valid HTML string and URL, storing a new snapshot SHALL produce a document containing all required fields: url (matching input), content_hash (SHA-256 hex digest of the HTML), raw_html (matching input), markdown (non-empty string), and scraped_at (valid ISO 8601 timestamp).

**Validates: Requirements 4.2**

### Property 4: Extraction log completeness

*For any* LLM extraction attempt (successful or failed), the resulting extraction_log document SHALL contain: url (non-empty string), prompt (non-empty string), response (string or null), error (string or null), error_type (string or null), execution_time_ms (non-negative float), extraction_version (non-empty string), and timestamp (valid ISO 8601 timestamp).

**Validates: Requirements 5.2**

### Property 5: Markdown conversion preserves structural elements

*For any* HTML document containing headings (h1-h6), unordered lists, ordered lists, tables, or hyperlinks, the markdown conversion SHALL produce output containing the equivalent markdown syntax (# for headings, - or * for lists, | for tables, [text](url) for links) while excluding content from nav, footer, and aside elements.

**Validates: Requirements 6.1**

### Property 6: Field validation rejects out-of-range values and nullifies them

*For any* extracted field value, the validator SHALL: accept IELTS scores in [0, 9] and reject values outside this range; accept TOEFL scores in [0, 120] and reject values outside; accept GPA in [0, 4.0] and reject values outside; accept non-negative fee amounts and reject negative values; accept dates matching YYYY-MM-DD that represent real calendar dates and reject others; accept admission_status only if it is one of OPEN, CLOSED, UPCOMING, or EXTENDED. Any rejected value SHALL be set to null in the output and a validation error SHALL be recorded with the field name, invalid value, and expected range.

**Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7**

### Property 7: Accuracy computation correctness

*For any* set of (extracted_record, ground_truth_record) pairs and a list of fields to compare, the accuracy validator SHALL: correctly identify matches and mismatches for each field; compute per-field accuracy as correct_count / total_count for each field; compute overall accuracy as total_correct / total_fields_checked; and include every mismatch in the report with expected and actual values.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4**

### Property 8: Below-target accuracy flagging

*For any* accuracy report where overall_accuracy is strictly less than the target (0.9), the report SHALL set below_target to true and include a non-empty lowest_accuracy_fields list containing the fields with accuracy below the target, sorted ascending by accuracy.

**Validates: Requirements 7.6**

### Property 9: Backward compatibility with existing records

*For any* valid Program_Record document in the old format (without source_evidence, verification, or extraction_version fields), deserializing it into the updated ProgramRecord model SHALL succeed with source_evidence as None, verification as default (verified=false, verified_by=None, verified_at=None, overall_confidence=0.0), and extraction_version as None.

**Validates: Requirements 9.4**

### Property 10: Pipeline failure isolation and result reporting

*For any* set of N URLs where K URLs fail at any pipeline stage, the pipeline SHALL: skip subsequent stages for each failed URL; continue processing all remaining N-K URLs; and report a result with success_count = (number of fully processed URLs) and failure_count = K.

**Validates: Requirements 10.2, 10.3, 10.4**

### Property 11: Overall confidence is bounded aggregate

*For any* set of per-field confidence scores (each in [0, 1]), the computed overall_confidence SHALL be a float in [0, 1] representing the mean of all per-field confidence scores.

**Validates: Requirements 3.4**

## Error Handling

### Pipeline Stage Errors

| Stage | Error Scenario | Handling |
|-------|---------------|----------|
| Playwright Fetch | Timeout / network error / browser crash | Log error with URL and university name. Skip all subsequent stages for this URL. Continue with next URL. |
| Snapshot Storage | MongoDB write failure | Log error. Skip subsequent stages for this URL. Continue with next URL. |
| Snapshot Storage | Content hash matches existing snapshot | Not an error — normal deduplication. Pipeline continues to markdown conversion (using existing snapshot's markdown or re-converting). |
| Markdown Conversion | HTML parsing failure / empty output | Log warning with URL. Skip LLM extraction for this URL. Continue with next URL. |
| LLM Extraction | API timeout / rate limit / 5xx error | Log to extraction_logs with error_type="api_error". Skip validation and storage. Continue with next URL. |
| LLM Extraction | Malformed JSON response | Log to extraction_logs with error_type="parse_error". Skip validation and storage. Continue with next URL. |
| LLM Extraction | Empty result (all fields null) | Log to extraction_logs with error_type="empty_result". Skip validation and storage. Continue with next URL. |
| Field Validation | Individual field out of range | Set field to null. Log validation error with field name, invalid value, expected range. Continue with remaining fields. |
| MongoDB Storage | Write/upsert failure | Log error with URL and document details. Count as failure. Continue with next URL. |

### Extraction Logging Guarantees

- Every LLM API call produces an extraction_log entry, regardless of success or failure.
- If the logging itself fails (MongoDB write error), the pipeline logs a warning but does NOT fail the URL processing — the extracted data is still stored.
- Extraction logs capture the full prompt to enable prompt debugging and version comparison.

### Validation Error Logging

The enhanced validator returns both the validated record AND a list of validation errors:

```python
@dataclass
class ValidationError:
    field_name: str      # e.g., "requirements.ielts_score"
    invalid_value: Any   # The original invalid value
    expected_range: str  # e.g., "[0, 9]"
    message: str         # Human-readable error message

@dataclass
class ValidationResult:
    record: dict                    # The validated record (invalid fields set to null)
    errors: list[ValidationError]   # List of validation errors encountered
```

## Testing Strategy

### Unit Tests (pytest)

Unit tests cover specific examples, edge cases, and component contracts:

- **Markdown converter**: Known HTML snippets → expected markdown output (headings, lists, tables preserved; nav/footer removed)
- **Snapshot storage**: Deduplication logic with same/different hashes
- **Extraction logger**: Log document structure for success and failure cases
- **Validator (enhanced)**: Specific valid/invalid values for each field type, validation error list contents
- **Accuracy validator**: Known extracted vs ground truth → expected accuracy scores
- **Schema backward compatibility**: Old-format documents deserialize correctly
- **Pipeline orchestration**: Stage ordering, failure isolation (mocked stages)

### Property-Based Tests (Hypothesis)

Property-based tests validate universal correctness properties using the [Hypothesis](https://hypothesis.readthedocs.io/) library for Python.

- **Library**: Hypothesis (Python)
- **Minimum iterations**: 100 per property
- **Tag format**: `# Feature: phase1-dataset-expansion, Property {N}: {title}`

| Property | Test Target | Generator Strategy |
|----------|-------------|-------------------|
| 1: Source evidence completeness | `extractor_llm.extract_with_llm()` (mocked LLM) | Generate random markdown content and university configs. Mock LLM to return structured responses with varying field presence. Verify source_evidence structure. |
| 2: Snapshot deduplication | `snapshot_storage.store_snapshot()` | Generate random URLs and HTML content. Pre-seed a snapshot with same hash. Verify no duplicate created. |
| 3: Snapshot document completeness | `snapshot_storage.store_snapshot()` | Generate random valid HTML strings and URLs. Verify all required fields present in stored document. |
| 4: Extraction log completeness | `extraction_logger.log_extraction()` | Generate random extraction parameters (url, prompt, response/error combinations, timing). Verify all fields present. |
| 5: Markdown preserves structure | `markdown_converter.convert_to_markdown()` | Generate random HTML with headings, lists, tables, links, nav, footer. Verify structural elements preserved and boilerplate removed. |
| 6: Field validation | `validator.validate_program_record()` | Generate random dicts with mix of valid/invalid field values (floats in/out of range, valid/invalid dates, valid/invalid statuses). Verify correct acceptance/rejection. |
| 7: Accuracy computation | `accuracy_validator.compare_records()` + `generate_accuracy_report()` | Generate random pairs of extracted and ground truth dicts with known matches/mismatches. Verify accuracy ratios are mathematically correct. |
| 8: Below-target flagging | `accuracy_validator.generate_accuracy_report()` | Generate comparison results where overall accuracy < 0.9. Verify below_target=true and lowest_accuracy_fields populated. |
| 9: Backward compatibility | `ProgramRecord` Pydantic model | Generate random old-format program record dicts (without new fields). Verify deserialization succeeds with correct defaults. |
| 10: Pipeline failure isolation | `pipeline.run_pipeline()` (mocked stages) | Generate random sets of URLs with random stage failures injected. Verify success/failure counts match expectations. |
| 11: Overall confidence | confidence computation function | Generate random lists of floats in [0,1]. Verify mean is computed correctly and result is in [0,1]. |

### Integration Tests

- **Snapshot round-trip**: Store a snapshot, retrieve it, verify all fields match
- **Extraction log persistence**: Run extraction (mocked LLM), verify log exists in MongoDB
- **Full pipeline (single URL)**: Run pipeline against a test HTML fixture, verify snapshot + extraction_log + program record all created
- **Accuracy validation end-to-end**: Load ground truth, compare against stored records, verify report structure
- **Index verification**: Verify indexes exist on snapshots and extraction_logs collections

### Test Execution

```bash
# Backend unit + property tests
cd backend && pytest tests/ -v --hypothesis-seed=0

# Run only property-based tests
cd backend && pytest tests/ -v -k "property" --hypothesis-seed=0

# Backend integration tests (requires MongoDB)
cd backend && pytest tests/integration/ -v

# Accuracy validation
cd backend && python -m backend.scripts.accuracy_validator --ground-truth data/ground_truth.json
```
