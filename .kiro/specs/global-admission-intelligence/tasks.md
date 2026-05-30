# Implementation Plan: Global Admission Intelligence Platform

## Overview

This plan implements a full-stack application that scrapes university admission pages, extracts structured program data, and serves it through a searchable web interface. The backend uses Python (FastAPI + Playwright + BeautifulSoup), the frontend uses TypeScript (Next.js), and data is stored in MongoDB. Implementation proceeds bottom-up: data models → scraping pipeline → API layer → frontend → integration wiring.

## Tasks

- [x] 1. Set up project structure, dependencies, and core data models
  - [x] 1.1 Create backend project structure with FastAPI and dependencies
    - Create `backend/` directory with `requirements.txt` including: fastapi, uvicorn, motor, pydantic, playwright, beautifulsoup4, hypothesis, pytest, httpx
    - Create `backend/api/`, `backend/scraper/`, `backend/tests/` directories
    - Create `backend/api/__init__.py`, `backend/scraper/__init__.py`, `backend/tests/__init__.py`
    - Create `backend/api/routes/`, `backend/api/services/`, `backend/api/db/`, `backend/api/models/` directories
    - _Requirements: 11.1, 11.6, 14.1_

  - [x] 1.2 Create frontend project structure with Next.js
    - Initialize Next.js project in `frontend/` with TypeScript, App Router, and Tailwind CSS
    - Create `frontend/lib/api.ts` stub, `frontend/components/` directory
    - _Requirements: 12.1, 12.5, 14.2_

  - [x] 1.3 Define Pydantic models and MongoDB schemas
    - Create `backend/api/models/schemas.py` with all Pydantic models: AdmissionStatus enum, DateFields, Requirements, Fee, Finance, Links, ProgramRecord, University, UpdateRecord, FeedItem
    - Create `backend/api/db/connection.py` with Motor async MongoDB connection management using MONGODB_URI environment variable
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 5.1, 5.2, 5.3, 5.4_

  - [x] 1.4 Create seed file (universities.json) with target universities
    - Create `backend/data/universities.json` with entries for IIT Jodhpur, IIT Bombay, Technical University of Munich, RWTH Aachen University, and University of Manchester
    - Each entry includes: name, short_name, country, city, website, and admission_urls array
    - _Requirements: 1.5, 13.1_

  - [x] 1.5 Create MongoDB index setup script
    - Create `backend/scripts/setup_indexes.py` that creates text indexes on programs collection (program_name, university_name, country, department, degree_type)
    - Create filter indexes on country, degree_type, requirements.ielts_score, requirements.gre_required, finance.tuition_fee.amount
    - Create indexes on updates (timestamp desc, program_id) and feed (created_at desc, TTL on expires_at)
    - _Requirements: 5.5, 5.6_

- [x] 2. Implement scraping pipeline
  - [x] 2.1 Implement Playwright page fetcher
    - Create `backend/scraper/fetcher.py` with `async def fetch_page(url: str) -> str` function
    - Use Playwright async API to launch browser, navigate to URL, wait for page load, return rendered HTML
    - Handle timeouts and network errors by raising FetchError with descriptive message
    - _Requirements: 1.1, 1.4_

  - [x] 2.2 Implement BeautifulSoup HTML parser
    - Create `backend/scraper/parser.py` with `def parse_html(html: str) -> str` function
    - Use BeautifulSoup to strip all HTML tags and return visible text content
    - Remove script and style elements before extracting text
    - _Requirements: 1.2_

  - [x]* 2.3 Write property test for HTML text extraction (Property 1)
    - **Property 1: HTML text extraction strips all markup**
    - Generate random HTML documents with nested tags, attributes, and text content using Hypothesis strategies
    - Assert output contains no HTML tags (`<...>`) and preserves all visible text
    - **Validates: Requirements 1.2**

  - [x] 2.4 Implement content hash computation and change detection
    - Create `backend/scraper/hasher.py` with `def compute_hash(text: str) -> str` returning SHA-256 hex digest
    - Create `backend/scraper/change_detector.py` with `def has_content_changed(url: str, new_hash: str, db) -> bool`
    - Query stored hash from programs collection by source_url, compare with new hash
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [x]* 2.5 Write property test for content hash determinism (Property 2)
    - **Property 2: Content hash determinism**
    - Generate random text strings of varying length
    - Assert same input always produces same hash, different inputs produce different hashes
    - **Validates: Requirements 2.1**

  - [x]* 2.6 Write property test for change detection logic (Property 3)
    - **Property 3: Change detection triggers extraction if and only if content changed**
    - Generate pairs of (stored_hash, new_content) with controlled same/different scenarios
    - Assert extraction is triggered iff hashes differ; when hashes match, only timestamp is updated
    - **Validates: Requirements 2.3, 2.4**

  - [x] 2.7 Implement regex-based data extractor
    - Create `backend/scraper/extractor_regex.py` with `def extract_with_regex(text: str, university_config: dict) -> dict | None`
    - Define regex patterns for: dates (YYYY-MM-DD), IELTS/TOEFL scores, GPA, fees with currency, degree types, program names
    - Return extracted fields dict or None if critical fields cannot be matched
    - _Requirements: 1.3, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

  - [x] 2.8 Implement LLM fallback extractor
    - Create `backend/scraper/extractor_llm.py` with `async def extract_with_llm(text: str, university_config: dict) -> dict`
    - Send text to LLM API with structured prompt requesting JSON output matching ProgramRecord fields
    - Parse LLM response into dict, raise ExtractionError on failure
    - _Requirements: 1.3, 3.7_

  - [x] 2.9 Implement field validator
    - Create `backend/scraper/validator.py` with `def validate_program_record(raw: dict) -> ProgramRecord`
    - Validate dates match YYYY-MM-DD format; validate IELTS in [0,9], TOEFL in [0,120], GPA in [0,4.0]; validate fees are non-negative
    - Set invalid fields to None, log validation errors
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

  - [x]* 2.10 Write property test for validation (Property 5)
    - **Property 5: Validation rejects invalid values and nullifies them**
    - Generate random dicts with mix of valid/invalid field values using Hypothesis
    - Assert valid values pass through unchanged, invalid values are set to None
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4**

  - [x]* 2.11 Write property test for extraction completeness (Property 4)
    - **Property 4: Extraction produces structurally complete ProgramRecords**
    - Generate structured text containing all field patterns
    - Assert resulting ProgramRecord contains all required field groups with unextractable fields set to None
    - **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

- [x] 3. Implement change tracking and feed system
  - [x] 3.1 Implement feed tracker and update record creation
    - Create `backend/scraper/feed_tracker.py` with `def track_changes(old_record, new_record, db) -> list[UpdateRecord]`
    - Compare old and new records for admission_status changes and deadline changes
    - Create UpdateRecord entries in updates collection with previous_value, new_value, change_type, timestamp
    - Create FeedItem entries in feed collection when status changes to OPEN or deadline changes
    - _Requirements: 9.2, 9.3, 10.1, 10.2_

  - [x]* 3.2 Write property test for status change tracking (Property 8)
    - **Property 8: Status changes produce complete UpdateRecords**
    - Generate random (old_record, new_record) pairs with status differences
    - Assert UpdateRecord contains program_id, previous status, new status, and timestamp
    - **Validates: Requirements 9.2, 9.3**

  - [x]* 3.3 Write property test for feed item creation (Property 9)
    - **Property 9: Feed items created on admission events**
    - Generate random status→OPEN transitions and deadline changes
    - Assert FeedItem is created with correct event_type and details
    - **Validates: Requirements 10.1, 10.2**

  - [x] 3.4 Implement full scraping pipeline orchestrator
    - Create `backend/scraper/pipeline.py` with `async def run_pipeline(seed_file: str) -> PipelineResult`
    - Orchestrate: load seed file → for each university URL: fetch → parse → hash check → extract (regex then LLM) → validate → store → track changes
    - Log count of successfully extracted records and failures at completion
    - _Requirements: 1.1, 1.2, 1.3, 1.5, 2.1, 2.3, 2.4, 13.2, 13.3_

- [x] 4. Checkpoint - Ensure scraping pipeline tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement backend API endpoints
  - [x] 5.1 Implement FastAPI app initialization and health endpoint
    - Create `backend/api/main.py` with FastAPI app, CORS middleware (allow Vercel origin), and router includes
    - Create `backend/api/routes/health.py` with GET /health returning status, db_connected boolean, and timestamp
    - _Requirements: 11.6, 14.1_

  - [x] 5.2 Implement search service and endpoint
    - Create `backend/api/services/search_service.py` with functions to build MongoDB text search queries with filter conditions
    - Create `backend/api/routes/search.py` with GET /search accepting q, country, degree, ielts_max, gre_required, tuition_min, tuition_max parameters
    - Apply all active filters as conjunction (AND), return matching ProgramRecords with count
    - Set query timeout to 2000ms, return 504 if exceeded
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 11.1_

  - [x]* 5.3 Write property test for search relevance (Property 6)
    - **Property 6: Search returns only relevant results from indexed fields**
    - Generate random program datasets and query terms
    - Assert every returned program contains the query term in at least one indexed field
    - **Validates: Requirements 6.1, 6.2**

  - [x]* 5.4 Write property test for filter conjunction correctness (Property 7)
    - **Property 7: Filter conjunction correctness**
    - Generate random programs and filter combinations
    - Assert every result satisfies ALL active filters, and no qualifying program is excluded
    - **Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5, 7.6**

  - [x] 5.5 Implement program detail endpoint
    - Create `backend/api/services/program_service.py` with function to fetch program by ID
    - Create `backend/api/routes/programs.py` with GET /program/{id} returning full ProgramRecord or 404
    - _Requirements: 11.2, 11.7_

  - [x] 5.6 Implement feed and updates endpoints
    - Create `backend/api/services/feed_service.py` with function to query feed items sorted by created_at descending, with limit/offset pagination
    - Create `backend/api/routes/feed.py` with GET /feed returning FeedItems with count
    - Create `backend/api/routes/updates.py` with GET /updates returning UpdateRecords with count
    - _Requirements: 10.3, 10.4, 11.3, 11.4_

  - [x]* 5.7 Write property test for feed ordering (Property 10)
    - **Property 10: Feed ordering is reverse chronological**
    - Generate random FeedItems with various timestamps
    - Assert feed query returns items sorted by created_at descending
    - **Validates: Requirements 10.3**

  - [x] 5.8 Implement universities endpoint
    - Create `backend/api/routes/universities.py` with GET /universities returning list of all University records
    - _Requirements: 11.5_

- [x] 6. Checkpoint - Ensure backend API tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 7. Implement frontend pages and components
  - [x] 7.1 Create API client and shared types
    - Create `frontend/lib/api.ts` with typed fetch functions: searchPrograms, getProgram, getFeed, getUpdates, getUniversities, checkHealth
    - Define TypeScript interfaces matching backend Pydantic models: ProgramRecord, University, UpdateRecord, FeedItem, SearchResponse, FeedResponse
    - Use environment variable NEXT_PUBLIC_API_URL for backend base URL
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5_

  - [x] 7.2 Create reusable UI components
    - Create `frontend/components/SearchBar.tsx` — search input with submit handler
    - Create `frontend/components/ProgramCard.tsx` — program summary card showing name, university, degree, status, deadline
    - Create `frontend/components/StatusBadge.tsx` — colored badge for OPEN/CLOSED/UPCOMING/EXTENDED
    - Create `frontend/components/FilterPanel.tsx` — filter controls for country, degree, IELTS, GRE, tuition range
    - Create `frontend/components/FeedItem.tsx` — feed entry display with event type, title, timestamp
    - _Requirements: 12.1, 12.2, 12.5_

  - [x] 7.3 Implement Home page
    - Create `frontend/app/page.tsx` with prominent search bar and recent feed items section
    - Fetch recent feed items from GET /feed on page load
    - Navigate to /search on form submit with query parameter
    - _Requirements: 12.1_

  - [x] 7.4 Implement Search Results page
    - Create `frontend/app/search/page.tsx` with search results grid and FilterPanel sidebar
    - Read query from URL params, call GET /search with query and active filters
    - Display ProgramCard for each result, show "No programs found" for empty results
    - Handle loading and error states
    - _Requirements: 12.2, 6.3_

  - [x] 7.5 Implement Program Detail page
    - Create `frontend/app/program/[id]/page.tsx` displaying all program fields
    - Show university info (name, country, city, website link), program info (name, degree, department, intake, status)
    - Show requirements section, finance section, dates section, and clickable source links
    - Show last updated date, handle 404 with error page
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 12.3_

  - [x] 7.6 Implement Feed page
    - Create `frontend/app/feed/page.tsx` rendering feed items and update records
    - Fetch from GET /feed and GET /updates, display in reverse chronological order
    - Support pagination with load more button
    - _Requirements: 12.4_

- [x] 8. Checkpoint - Ensure frontend builds successfully
  - Ensure all tests pass, ask the user if questions arise.

- [x] 9. Integration wiring and deployment configuration
  - [x] 9.1 Create backend entry point and CLI commands
    - Create `backend/run.py` with uvicorn server startup
    - Add CLI command to trigger scraping pipeline: `python -m backend.scraper.pipeline`
    - Wire all route modules into FastAPI app in main.py
    - _Requirements: 14.1_

  - [x] 9.2 Create deployment configuration files
    - Create `backend/Dockerfile` or `render.yaml` for Render deployment with Python runtime, install Playwright browsers
    - Create `frontend/next.config.js` with API rewrite rules or environment variable configuration for Vercel
    - Create `.env.example` files for both backend and frontend with required environment variables
    - _Requirements: 14.1, 14.2, 14.3, 14.4_

  - [x] 9.3 Wire frontend to backend and verify end-to-end flow
    - Ensure frontend API client points to correct backend URL via environment variable
    - Verify search → results → detail page navigation works with populated database
    - Verify feed page displays items from feed collection
    - _Requirements: 12.1, 12.2, 12.3, 12.4_

- [x] 10. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties using Hypothesis (Python)
- Backend uses Python (FastAPI, Motor, Playwright, BeautifulSoup, Hypothesis)
- Frontend uses TypeScript (Next.js, React, Tailwind CSS)
- All MongoDB operations use Motor async driver
- Deployment targets free-tier infrastructure: Render (backend), Vercel (frontend), MongoDB Atlas (database)

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2", "1.4"] },
    { "id": 1, "tasks": ["1.3", "1.5"] },
    { "id": 2, "tasks": ["2.1", "2.2", "2.4"] },
    { "id": 3, "tasks": ["2.3", "2.5", "2.6", "2.7", "2.8", "2.9"] },
    { "id": 4, "tasks": ["2.10", "2.11", "3.1"] },
    { "id": 5, "tasks": ["3.2", "3.3", "3.4"] },
    { "id": 6, "tasks": ["5.1", "5.2", "5.5", "5.6", "5.8"] },
    { "id": 7, "tasks": ["5.3", "5.4", "5.7", "7.1"] },
    { "id": 8, "tasks": ["7.2"] },
    { "id": 9, "tasks": ["7.3", "7.4", "7.5", "7.6"] },
    { "id": 10, "tasks": ["9.1", "9.2"] },
    { "id": 11, "tasks": ["9.3"] }
  ]
}
```
