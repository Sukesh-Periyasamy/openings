# Design Document: Global Admission Intelligence Platform

## Overview

The Global Admission Intelligence Platform is a full-stack application that scrapes university admission pages, extracts structured program data, and serves it through a searchable web interface. The system uses a pipeline architecture: Playwright fetches rendered pages, BeautifulSoup parses HTML, regex rules (with LLM fallback) extract structured fields, and MongoDB stores the results. A FastAPI backend exposes REST endpoints consumed by a Next.js frontend.

The MVP targets 5 universities (~20 programs) deployed entirely on free-tier infrastructure: MongoDB Atlas, Render (backend), and Vercel (frontend).

### Key Design Decisions

1. **Content-hash-based change detection** — Avoids redundant extraction by hashing page content and comparing against stored hashes before triggering the extraction pipeline.
2. **Regex-first extraction with LLM fallback** — Regex rules are fast and deterministic; LLM extraction handles pages where regex patterns fail, keeping costs low while maintaining coverage.
3. **MongoDB Text Search over dedicated search engines** — Sufficient for the MVP scale (~20 programs) and avoids additional infrastructure (Elasticsearch/Meilisearch).
4. **Separate collections for feed and updates** — Decouples the change-tracking concern from program data, enabling efficient reverse-chronological queries without scanning the programs collection.
5. **Seed file configuration** — Universities and their target URLs are defined in a JSON file, making it easy to add new sources without code changes.

## Architecture

```mermaid
graph TD
    subgraph "Scraping Pipeline"
        SEED[universities.json] --> SCHEDULER[Scheduler / CLI Trigger]
        SCHEDULER --> PLAYWRIGHT[Playwright Fetcher]
        PLAYWRIGHT --> BS4[BeautifulSoup Parser]
        BS4 --> HASH[Content Hash Check]
        HASH -->|Changed| REGEX[Regex Extractor]
        HASH -->|Unchanged| SKIP[Skip & Log]
        REGEX -->|Success| VALIDATE[Validator]
        REGEX -->|Fail| LLM[LLM Fallback Extractor]
        LLM --> VALIDATE
        VALIDATE --> STORE[MongoDB Writer]
    end

    subgraph "Backend (FastAPI on Render)"
        API[FastAPI App]
        API --> SEARCH[Search Service]
        API --> PROGRAM[Program Service]
        API --> FEED[Feed Service]
        API --> HEALTH[Health Endpoint]
    end

    subgraph "Database (MongoDB Atlas)"
        UNIVERSITIES[(universities)]
        PROGRAMS[(programs)]
        UPDATES[(updates)]
        FEEDCOL[(feed)]
    end

    subgraph "Frontend (Next.js on Vercel)"
        HOME[Home Page]
        SEARCHPAGE[Search Results Page]
        DETAIL[Program Detail Page]
        FEEDPAGE[Feed Page]
    end

    STORE --> UNIVERSITIES
    STORE --> PROGRAMS
    STORE --> UPDATES
    STORE --> FEEDCOL

    API --> UNIVERSITIES
    API --> PROGRAMS
    API --> UPDATES
    API --> FEEDCOL

    HOME --> API
    SEARCHPAGE --> API
    DETAIL --> API
    FEEDPAGE --> API
```

### Deployment Architecture

```mermaid
graph LR
    USER[Student Browser] --> VERCEL[Vercel - Next.js Frontend]
    VERCEL --> RENDER[Render - FastAPI Backend]
    RENDER --> ATLAS[MongoDB Atlas Free Tier]
    RENDER --> SCRAPER[Scraping Pipeline - Scheduled via Render Cron or manual trigger]
    SCRAPER --> ATLAS
```

- **Render free tier**: Hosts the FastAPI backend. The scraper runs as a CLI command or scheduled cron job within the same service.
- **Vercel free tier**: Hosts the Next.js frontend with SSR/ISR for program pages.
- **MongoDB Atlas free tier**: 512 MB storage, shared cluster — sufficient for ~20 programs with full text indexes.

## Components and Interfaces

### 1. Scraping Pipeline (`backend/scraper/`)

| Module | Responsibility |
|--------|---------------|
| `fetcher.py` | Uses Playwright (async) to navigate to a URL and return rendered HTML |
| `parser.py` | Uses BeautifulSoup to extract text content from HTML |
| `hasher.py` | Computes SHA-256 content hash from page body text |
| `extractor_regex.py` | Applies regex patterns to extract structured fields from text |
| `extractor_llm.py` | Sends text to an LLM API for structured extraction when regex fails |
| `validator.py` | Validates extracted fields (date formats, score ranges, fee values) |
| `pipeline.py` | Orchestrates the full fetch → parse → hash → extract → validate → store flow |
| `change_detector.py` | Compares computed hash against stored hash, triggers re-extraction on mismatch |
| `feed_tracker.py` | Detects status/deadline changes and creates Update_Records and Feed_Items |

#### Interfaces

```python
# fetcher.py
async def fetch_page(url: str) -> str:
    """Returns rendered HTML string. Raises FetchError on failure."""

# parser.py
def parse_html(html: str) -> str:
    """Returns extracted text content from HTML."""

# hasher.py
def compute_hash(text: str) -> str:
    """Returns SHA-256 hex digest of the text content."""

# extractor_regex.py
def extract_with_regex(text: str, university_config: dict) -> dict | None:
    """Returns extracted fields dict or None if extraction fails."""

# extractor_llm.py
async def extract_with_llm(text: str, university_config: dict) -> dict:
    """Returns extracted fields dict from LLM. Raises ExtractionError on failure."""

# validator.py
def validate_program_record(raw: dict) -> ProgramRecord:
    """Validates and returns a ProgramRecord. Sets invalid fields to None."""

# pipeline.py
async def run_pipeline(seed_file: str) -> PipelineResult:
    """Runs full scraping pipeline for all universities in seed file."""

# change_detector.py
def has_content_changed(url: str, new_hash: str, db: Database) -> bool:
    """Returns True if content hash differs from stored value."""

# feed_tracker.py
def track_changes(old_record: ProgramRecord | None, new_record: ProgramRecord, db: Database) -> list[UpdateRecord]:
    """Compares old and new records, creates update/feed entries for changes."""
```

### 2. Backend API (`backend/api/`)

| Module | Responsibility |
|--------|---------------|
| `main.py` | FastAPI app initialization, CORS, middleware |
| `routes/search.py` | GET /search endpoint with query and filter params |
| `routes/programs.py` | GET /program/{id} endpoint |
| `routes/feed.py` | GET /feed endpoint |
| `routes/updates.py` | GET /updates endpoint |
| `routes/universities.py` | GET /universities endpoint |
| `routes/health.py` | GET /health endpoint |
| `services/search_service.py` | Builds MongoDB text search + filter queries |
| `services/program_service.py` | Fetches individual program records |
| `services/feed_service.py` | Fetches feed items in reverse chronological order |
| `models/schemas.py` | Pydantic models for request/response validation |
| `db/connection.py` | MongoDB connection management via Motor (async driver) |

#### API Endpoint Signatures

```
GET /search?q=<query>&country=<str>&degree=<str>&ielts_max=<float>&gre_required=<bool>&tuition_min=<int>&tuition_max=<int>
  → { results: ProgramRecord[], count: int }

GET /program/{id}
  → ProgramRecord | 404

GET /feed?limit=<int>&offset=<int>
  → { items: FeedItem[], count: int }

GET /updates?limit=<int>&offset=<int>
  → { items: UpdateRecord[], count: int }

GET /universities
  → { universities: University[] }

GET /health
  → { status: "ok", db_connected: bool, timestamp: str }
```

### 3. Frontend (`frontend/`)

| Page/Component | Responsibility |
|----------------|---------------|
| `app/page.tsx` | Home page with search bar + recent feed |
| `app/search/page.tsx` | Search results with filter sidebar |
| `app/program/[id]/page.tsx` | Program detail page |
| `app/feed/page.tsx` | Full feed/updates page |
| `components/SearchBar.tsx` | Reusable search input component |
| `components/ProgramCard.tsx` | Program summary card for search results |
| `components/FilterPanel.tsx` | Filter controls (country, degree, scores, fees) |
| `components/FeedItem.tsx` | Feed entry display component |
| `components/StatusBadge.tsx` | Admission status badge (OPEN/CLOSED/UPCOMING/EXTENDED) |
| `lib/api.ts` | API client functions wrapping fetch calls to backend |

## Data Models

### MongoDB Collections

#### `universities` Collection

```json
{
  "_id": "ObjectId",
  "name": "Technical University of Munich",
  "short_name": "TUM",
  "country": "Germany",
  "city": "Munich",
  "website": "https://www.tum.de",
  "admission_urls": ["https://www.tum.de/en/studies/application"],
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z"
}
```

#### `programs` Collection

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
    "program_page": "https://www.tum.de/en/studies/degree-programs/detail/computer-science",
    "admission_page": "https://www.tum.de/en/studies/application",
    "apply_link": "https://campus.tum.de/apply"
  },
  "content_hash": "a3f2b8c1...",
  "source_url": "https://www.tum.de/en/studies/application",
  "last_checked_at": "2024-01-15T12:00:00Z",
  "last_updated_at": "2024-01-15T10:00:00Z",
  "created_at": "2024-01-15T10:00:00Z"
}
```

#### `updates` Collection

```json
{
  "_id": "ObjectId",
  "program_id": "ObjectId (ref: programs)",
  "university_name": "Technical University of Munich",
  "program_name": "M.Sc. Computer Science",
  "change_type": "status_changed",
  "previous_value": "UPCOMING",
  "new_value": "OPEN",
  "timestamp": "2024-01-15T12:00:00Z"
}
```

#### `feed` Collection

```json
{
  "_id": "ObjectId",
  "program_id": "ObjectId (ref: programs)",
  "university_name": "Technical University of Munich",
  "program_name": "M.Sc. Computer Science",
  "event_type": "admission_opened",
  "title": "M.Sc. Computer Science at TUM is now accepting applications",
  "details": {
    "new_status": "OPEN",
    "deadline": "2025-01-15"
  },
  "created_at": "2024-01-15T12:00:00Z",
  "expires_at": "2024-02-14T12:00:00Z"
}
```

### Pydantic Models (Backend)

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class AdmissionStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    UPCOMING = "UPCOMING"
    EXTENDED = "EXTENDED"

class DateFields(BaseModel):
    application_open_date: Optional[str] = None  # YYYY-MM-DD
    application_deadline: Optional[str] = None
    decision_date: Optional[str] = None

class Requirements(BaseModel):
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
    amount: Optional[float] = None
    currency: Optional[str] = None

class Finance(BaseModel):
    application_fee: Optional[Fee] = None
    tuition_fee: Optional[Fee] = None

class Links(BaseModel):
    program_page: Optional[str] = None
    admission_page: Optional[str] = None
    apply_link: Optional[str] = None

class ProgramRecord(BaseModel):
    id: str = Field(alias="_id")
    university_id: str
    university_name: str
    program_name: str
    degree_type: Optional[str] = None
    department: Optional[str] = None
    admission_status: AdmissionStatus
    intake: Optional[str] = None
    dates: DateFields
    requirements: Requirements
    finance: Finance
    links: Links
    content_hash: Optional[str] = None
    source_url: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

class University(BaseModel):
    id: str = Field(alias="_id")
    name: str
    short_name: str
    country: str
    city: str
    website: str

class UpdateRecord(BaseModel):
    id: str = Field(alias="_id")
    program_id: str
    university_name: str
    program_name: str
    change_type: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    timestamp: datetime

class FeedItem(BaseModel):
    id: str = Field(alias="_id")
    program_id: str
    university_name: str
    program_name: str
    event_type: str
    title: str
    details: dict
    created_at: datetime
    expires_at: datetime
```

### Indexes

```javascript
// programs collection
db.programs.createIndex({
  program_name: "text",
  university_name: "text",
  country: "text",
  department: "text",
  degree_type: "text"
})
db.programs.createIndex({ country: 1 })
db.programs.createIndex({ degree_type: 1 })
db.programs.createIndex({ "requirements.ielts_score": 1 })
db.programs.createIndex({ "requirements.gre_required": 1 })
db.programs.createIndex({ "finance.tuition_fee.amount": 1 })
db.programs.createIndex({ university_id: 1 })

// updates collection
db.updates.createIndex({ timestamp: -1 })
db.updates.createIndex({ program_id: 1 })

// feed collection
db.feed.createIndex({ created_at: -1 })
db.feed.createIndex({ expires_at: 1 }, { expireAfterSeconds: 0 })
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: HTML text extraction strips all markup

*For any* valid HTML document, parsing it with the text extractor should produce a string that contains no HTML tags and preserves all visible text content from the original document.

**Validates: Requirements 1.2**

### Property 2: Content hash determinism

*For any* text input, computing the content hash twice on the same input should produce identical hash values, and computing the hash on two different inputs should produce different hash values (with overwhelming probability).

**Validates: Requirements 2.1**

### Property 3: Change detection triggers extraction if and only if content changed

*For any* page URL with a stored content hash, re-fetching the page should trigger extraction if and only if the newly computed hash differs from the stored hash. When hashes match, extraction is skipped and only the check timestamp is updated.

**Validates: Requirements 2.3, 2.4**

### Property 4: Extraction produces structurally complete ProgramRecords

*For any* successful extraction (regex or LLM), the resulting ProgramRecord should contain all required field groups: university fields (name, short_name, country, city, website), program fields (program_name, degree_type, department, admission_status, intake), date fields, requirement fields, finance fields, and link fields — with unextractable fields explicitly set to null.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

### Property 5: Validation rejects invalid values and nullifies them

*For any* extracted field value, the validator should: accept dates matching YYYY-MM-DD format and reject others; accept IELTS scores in [0, 9], TOEFL scores in [0, 120], and GPA in [0, 4.0] and reject values outside these ranges; accept non-negative fee amounts and reject negative values. Any rejected value should be set to null in the output record.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 6: Search returns only relevant results from indexed fields

*For any* search query term and set of programs in the database, every program returned by the search engine must contain the query term (or a stemmed variant) in at least one of the indexed fields: program_name, university_name, country, department, or degree_type.

**Validates: Requirements 6.1, 6.2**

### Property 7: Filter conjunction correctness

*For any* combination of active filters (country, degree_type, ielts_max, gre_required, tuition_min, tuition_max) applied to a set of programs, every program in the result set must satisfy ALL active filter conditions simultaneously, and no program satisfying all conditions should be excluded from the result set.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5, 7.6**

### Property 8: Status changes produce complete UpdateRecords

*For any* program whose admission_status changes from one valid value to a different valid value, the system should create an UpdateRecord containing the program_id, previous status value, new status value, and a timestamp — and the program's stored admission_status should equal the new value.

**Validates: Requirements 9.2, 9.3**

### Property 9: Feed items created on admission events

*For any* program whose admission_status changes to OPEN, or whose application_deadline changes, the Feed_Service should create a FeedItem containing the program_id, event_type, and relevant details (new status or old/new deadline values).

**Validates: Requirements 10.1, 10.2**

### Property 10: Feed ordering is reverse chronological

*For any* set of FeedItems in the feed collection, querying the feed should return items sorted by created_at in descending order (newest first), such that for every consecutive pair of items in the result, the earlier item's created_at is greater than or equal to the later item's created_at.

**Validates: Requirements 10.3**

## Error Handling

### Scraping Pipeline Errors

| Error Scenario | Handling Strategy |
|----------------|-------------------|
| Page fetch timeout / network error | Log error with university name, URL, timestamp, error details. Skip this university, continue with others. Retry on next scheduled run. |
| Playwright browser crash | Catch exception, restart browser context, retry once. If retry fails, log and skip. |
| BeautifulSoup parse failure | Log malformed HTML warning. Attempt extraction on raw text. If that fails, skip page. |
| Regex extraction returns no matches | Fall back to LLM extraction. If LLM also fails, log and skip. |
| LLM API timeout / rate limit | Log error, skip extraction for this page. Do not retry immediately (respect rate limits). |
| LLM returns malformed response | Log response, attempt to parse partial data. Set unparseable fields to null. |
| Validation failure on extracted field | Set field to null, log validation error with field name and invalid value. Continue with remaining fields. |
| Content hash computation failure | Log error, treat as "changed" (trigger extraction to be safe). |

### API Errors

| Error Scenario | Handling Strategy |
|----------------|-------------------|
| MongoDB connection failure | Return 503 Service Unavailable. Health endpoint reports `db_connected: false`. |
| Invalid search query (empty or too long) | Return 400 Bad Request with descriptive message. |
| Program ID not found | Return 404 Not Found with message: "Program not found". |
| Invalid filter parameter values | Ignore invalid filters, apply only valid ones. Log warning. |
| Request timeout (>2s for search) | MongoDB query timeout set to 2000ms. Return 504 if exceeded. |

### Frontend Errors

| Error Scenario | Handling Strategy |
|----------------|-------------------|
| API unreachable | Display user-friendly error message: "Unable to load data. Please try again." Show retry button. |
| Empty search results | Display "No programs found" message with suggestion to broaden search. |
| Slow API response | Show loading skeleton/spinner. Timeout after 10s with error message. |
| Invalid program ID in URL | Display 404 page with link back to search. |

### Data Integrity

- **Null over guessing**: If any field cannot be reliably extracted, it is stored as null rather than a potentially incorrect value.
- **Atomic updates**: Program record updates use MongoDB's `findOneAndUpdate` with the full document to prevent partial writes.
- **Feed TTL**: Feed items have a 30-day TTL via MongoDB TTL index (`expires_at` field), ensuring automatic cleanup.
- **Idempotent pipeline**: Running the scraper twice on unchanged content produces no database changes (hash check prevents re-extraction).

## Testing Strategy

### Unit Tests (pytest)

Unit tests cover specific examples, edge cases, and component contracts:

- **Validator tests**: Specific valid/invalid date strings, score values, fee amounts
- **Parser tests**: Known HTML snippets → expected text output
- **Hasher tests**: Known inputs → expected SHA-256 outputs
- **API route tests**: FastAPI TestClient with mocked database
- **Pydantic model tests**: Serialization/deserialization of model instances
- **Error handling tests**: Verify correct HTTP status codes for error scenarios

### Property-Based Tests (Hypothesis)

Property-based tests validate universal correctness properties using the [Hypothesis](https://hypothesis.readthedocs.io/) library for Python:

- **Library**: Hypothesis (Python)
- **Minimum iterations**: 100 per property
- **Tag format**: `# Feature: global-admission-intelligence, Property {N}: {title}`

Each correctness property (1-10) maps to a single property-based test:

| Property | Test Target | Generator Strategy |
|----------|-------------|-------------------|
| 1: HTML text extraction | `parser.parse_html()` | Generate random HTML with `hypothesis.strategies` for nested tags, attributes, text content |
| 2: Hash determinism | `hasher.compute_hash()` | Generate random text strings of varying length |
| 3: Change detection | `change_detector.has_content_changed()` | Generate pairs of (stored_hash, new_content) with controlled same/different scenarios |
| 4: Record completeness | `extractor_regex.extract_with_regex()` | Generate structured text containing all field patterns |
| 5: Validation | `validator.validate_program_record()` | Generate random dicts with mix of valid/invalid field values |
| 6: Search relevance | `search_service.search()` | Generate random program datasets and query terms |
| 7: Filter conjunction | `search_service.filter()` | Generate random programs and filter combinations |
| 8: Status change tracking | `feed_tracker.track_changes()` | Generate random (old_record, new_record) pairs with status differences |
| 9: Feed creation | `feed_tracker.track_changes()` | Generate random status→OPEN transitions and deadline changes |
| 10: Feed ordering | `feed_service.get_feed()` | Generate random FeedItems with various timestamps |

### Integration Tests

Integration tests verify end-to-end behavior with real (or containerized) dependencies:

- **Database integration**: Verify collections, indexes, and queries against a test MongoDB instance
- **Scraping integration**: Verify Playwright fetches and parses a known test page (1-2 examples)
- **API integration**: Full request/response cycle through FastAPI with populated test database
- **Seeding integration**: Run seed pipeline against test URLs, verify ≥20 records created

### Frontend Tests

- **Component tests** (React Testing Library): Verify rendering of ProgramCard, FilterPanel, SearchBar, FeedItem
- **Page tests**: Verify pages render correctly with mocked API responses
- **Responsive tests**: Snapshot tests at desktop and mobile viewports

### Test Execution

```bash
# Backend unit + property tests
cd backend && pytest tests/ -v --hypothesis-seed=0

# Backend integration tests (requires MongoDB)
cd backend && pytest tests/integration/ -v

# Frontend tests
cd frontend && npm test -- --run
```
