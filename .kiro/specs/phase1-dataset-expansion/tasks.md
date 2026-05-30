# Implementation Plan: Phase 1 Dataset Expansion

## Overview

Transform the Global Admission Intelligence Platform from a 5-university prototype to a 10-university production-quality dataset. Implementation follows the pipeline execution order: expand seed data, create new modules (markdown converter, snapshot storage, extraction logger), update the LLM extractor and validator, rewire the pipeline, extend schemas, set up MongoDB indexes, and build accuracy validation tooling.

## Tasks

- [x] 1. Expand seed file and set up data models
  - [x] 1.1 Expand universities.json to 10 universities with 2-3 URLs each
    - Add IIT Madras, University of Leeds, Arizona State University, UT Dallas, and Northeastern University entries
    - Each university must have 2-3 curated admission page URLs pointing to specific graduate program pages
    - Ensure coverage across India, Germany, UK, and USA (at least 4 countries)
    - Total URLs should be between 20 and 30
    - _Requirements: 1.1, 1.2, 1.3, 1.4_

  - [x] 1.2 Extend Pydantic schemas with SourceEvidence, Verification, Snapshot, and ExtractionLog models
    - Add `SourceEvidence` model with fields: value (Any), source_text (Optional[str]), source_url (Optional[str]), confidence (float, 0-1)
    - Add `SourceEvidenceMap` model with Optional[SourceEvidence] for each extractable field (ielts_score, toefl_score, gre_required, minimum_gpa, application_fee, tuition_fee, application_deadline, application_open_date, admission_status)
    - Add `Verification` model with fields: verified (bool, default False), verified_by (Optional[str]), verified_at (Optional[datetime]), overall_confidence (float, 0-1)
    - Add `Snapshot` model with fields: id, url, content_hash, raw_html, markdown, scraped_at
    - Add `ExtractionLog` model with fields: id, url, prompt, response, error, error_type, execution_time_ms, extraction_version, timestamp
    - Extend `ProgramRecord` to include source_evidence (Optional[SourceEvidenceMap]), verification (Verification), extraction_version (Optional[str])
    - Ensure backward compatibility: missing new fields default to None or default values
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [ ]* 1.3 Write property test for backward compatibility (Property 9)
    - **Property 9: Backward compatibility with existing records**
    - Generate random old-format program record dicts (without source_evidence, verification, extraction_version)
    - Verify deserialization into updated ProgramRecord succeeds with correct defaults
    - **Validates: Requirements 9.4**

- [x] 2. Implement markdown converter module
  - [x] 2.1 Create `backend/scraper/markdown_converter.py`
    - Implement `convert_to_markdown(html: str) -> str` function
    - Use a library (e.g., markdownify or html2text) to convert HTML to markdown
    - Remove navigation (`<nav>`), footer (`<footer>`), sidebar (`<aside>`) elements before conversion
    - Preserve headings (h1-h6), lists (ul/ol), tables, and hyperlinks in markdown output
    - Handle edge cases: empty HTML, malformed HTML, HTML with only boilerplate
    - _Requirements: 6.1_

  - [ ]* 2.2 Write property test for markdown structural preservation (Property 5)
    - **Property 5: Markdown conversion preserves structural elements**
    - Generate random HTML with headings, lists, tables, links, nav, and footer elements
    - Verify structural elements (headings → #, lists → - or *, tables → |, links → [text](url)) are preserved
    - Verify nav/footer/aside content is excluded from output
    - **Validates: Requirements 6.1**

  - [ ]* 2.3 Write unit tests for markdown converter
    - Test known HTML snippets produce expected markdown output
    - Test nav/footer/aside removal
    - Test empty and malformed HTML handling
    - _Requirements: 6.1_

- [x] 3. Implement snapshot storage module
  - [x] 3.1 Create `backend/scraper/snapshot_storage.py`
    - Implement `store_snapshot(url, raw_html, markdown, db) -> Optional[str]`
    - Compute SHA-256 hash of raw_html for content_hash
    - Query most recent snapshot for the URL and compare content_hash
    - If hash matches, return None (deduplicated)
    - If hash differs or no prior snapshot, insert new snapshot document with url, content_hash, raw_html, markdown, scraped_at
    - Implement `get_latest_snapshot(url, db) -> Optional[dict]`
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

  - [ ]* 3.2 Write property test for snapshot deduplication (Property 2)
    - **Property 2: Snapshot deduplication by content hash**
    - Generate random URLs and HTML content, pre-seed a snapshot with same hash
    - Verify no duplicate snapshot is created when content_hash matches
    - **Validates: Requirements 4.3**

  - [ ]* 3.3 Write property test for snapshot document completeness (Property 3)
    - **Property 3: Snapshot document completeness**
    - Generate random valid HTML strings and URLs
    - Verify stored document contains all required fields: url, content_hash (SHA-256 hex), raw_html, markdown (non-empty), scraped_at (valid timestamp)
    - **Validates: Requirements 4.2**

- [x] 4. Implement extraction logger module
  - [x] 4.1 Create `backend/scraper/extraction_logger.py`
    - Implement `log_extraction(url, prompt, response, error, error_type, execution_time_ms, extraction_version, db) -> str`
    - Always insert a document into the `extraction_logs` collection regardless of success/failure
    - Document contains: url, prompt, response (or None), error (or None), error_type (or None), execution_time_ms, extraction_version, timestamp
    - Return the inserted document _id as string
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

  - [ ]* 4.2 Write property test for extraction log completeness (Property 4)
    - **Property 4: Extraction log completeness**
    - Generate random extraction parameters (url, prompt, response/error combinations, timing values)
    - Verify all required fields are present in the stored document
    - **Validates: Requirements 5.2**

- [x] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Update LLM extractor for markdown input and source evidence
  - [x] 6.1 Update `backend/scraper/extractor_llm.py` with new extraction prompt
    - Replace existing prompt with EXTRACTION_PROMPT_V1 that accepts markdown input
    - Prompt instructs LLM to return source_evidence (value, source_text, confidence) for each field
    - Update function signature to accept markdown text instead of plain text
    - Add extraction_version parameter (default "v1.0")
    - Integrate extraction_logger: log every LLM call (success and failure) with prompt, response, timing, errors
    - Handle LLM failures: timeout, malformed JSON, empty results — log with appropriate error_type
    - _Requirements: 6.2, 6.3, 6.4, 6.5, 2.1, 2.3, 2.4_

  - [ ]* 6.2 Write property test for source evidence completeness (Property 1)
    - **Property 1: Source evidence completeness and validity**
    - Generate random markdown content and university configs, mock LLM responses
    - Verify every extractable field has a source_evidence entry with value, source_text, source_url, and confidence in [0, 1]
    - **Validates: Requirements 2.1, 2.2**

- [x] 7. Enhance field validator with error logging
  - [x] 7.1 Update `backend/scraper/validator.py` with enhanced validation and error reporting
    - Validate IELTS scores in [0, 9], TOEFL in [0, 120], GPA in [0, 4.0]
    - Validate fee amounts are non-negative
    - Validate dates match YYYY-MM-DD format and represent real calendar dates
    - Validate admission_status is one of: OPEN, CLOSED, UPCOMING, EXTENDED
    - Return `ValidationResult` with validated record (invalid fields set to null) and list of `ValidationError` objects
    - Each ValidationError contains: field_name, invalid_value, expected_range, message
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_

  - [ ]* 7.2 Write property test for field validation (Property 6)
    - **Property 6: Field validation rejects out-of-range values and nullifies them**
    - Generate random dicts with mix of valid/invalid field values
    - Verify correct acceptance/rejection for each field type
    - Verify rejected values are set to null and validation errors are recorded
    - **Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7**

  - [ ]* 7.3 Write unit tests for validator edge cases
    - Test boundary values for each field (0, 9 for IELTS; 0, 120 for TOEFL; etc.)
    - Test invalid date formats and impossible dates (e.g., Feb 30)
    - Test invalid admission_status values
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_

- [x] 8. Rewire pipeline with new execution order
  - [x] 8.1 Update `backend/scraper/pipeline.py` with new stage execution order
    - Implement pipeline stages in order: Playwright fetch → Snapshot storage → Markdown conversion → LLM extraction (with source evidence) → Field validation → MongoDB storage
    - Remove regex-first extraction logic
    - On stage failure: log error with stage name, URL, and error details; skip subsequent stages for that URL
    - Continue processing remaining URLs after any single URL failure
    - After run completes, log total success_count and failure_count
    - Compute overall_confidence as mean of per-field confidence scores from source_evidence
    - Store extraction_version on each program record
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 3.4, 3.5_

  - [ ]* 8.2 Write property test for pipeline failure isolation (Property 10)
    - **Property 10: Pipeline failure isolation and result reporting**
    - Generate random sets of URLs with random stage failures injected (mocked stages)
    - Verify failed URLs are skipped, remaining URLs continue, and success/failure counts are correct
    - **Validates: Requirements 10.2, 10.3, 10.4**

  - [ ]* 8.3 Write property test for overall confidence computation (Property 11)
    - **Property 11: Overall confidence is bounded aggregate**
    - Generate random lists of floats in [0, 1]
    - Verify mean is computed correctly and result is in [0, 1]
    - **Validates: Requirements 3.4**

- [x] 9. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Set up MongoDB indexes and collections
  - [x] 10.1 Update `backend/scripts/setup_indexes.py` with new collection indexes
    - Create index on `snapshots` collection: `{ url: 1, scraped_at: -1 }`
    - Create index on `extraction_logs` collection: `{ url: 1, timestamp: -1 }`
    - Ensure `universities`, `programs`, `snapshots`, `updates`, `feed`, and `extraction_logs` collections exist
    - No TTL indexes (data retained indefinitely)
    - _Requirements: 11.1, 11.2, 11.3, 11.4_

- [ ] 11. Build accuracy validation tooling
  - [x] 11.1 Create `backend/scripts/accuracy_validator.py`
    - Implement `compare_records(extracted, ground_truth, fields) -> dict` that identifies matches/mismatches per field
    - Implement `generate_accuracy_report(comparisons, target_accuracy=0.9) -> dict` that computes per-field accuracy, overall accuracy, below_target flag, lowest_accuracy_fields, and incorrect_extractions list
    - Flag result as below target when overall accuracy < 90%
    - List fields with lowest accuracy sorted ascending
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_

  - [x] 11.2 Create ground truth template file `backend/data/ground_truth.json`
    - Create JSON file with structure for manually verified program data
    - Include fields: url, university_name, program_name, and a fields object with all extractable field values
    - Populate with at least 2-3 sample entries for initial testing
    - _Requirements: 7.1_

  - [ ]* 11.3 Write property test for accuracy computation (Property 7)
    - **Property 7: Accuracy computation correctness**
    - Generate random pairs of extracted and ground truth dicts with known matches/mismatches
    - Verify per-field accuracy ratios and overall accuracy are mathematically correct
    - **Validates: Requirements 7.1, 7.2, 7.3, 7.4**

  - [ ]* 11.4 Write property test for below-target flagging (Property 8)
    - **Property 8: Below-target accuracy flagging**
    - Generate comparison results where overall accuracy < 0.9
    - Verify below_target=true and lowest_accuracy_fields is non-empty and sorted ascending by accuracy
    - **Validates: Requirements 7.6**

- [x] 12. Update API to serve extended program records
  - [x] 12.1 Update API routes to include source_evidence, verification, and extraction_version in responses
    - Modify program endpoints to return the new fields in API responses
    - Ensure missing fields (for old records) return null/default values
    - Add verification update endpoint for operators to mark records as verified (atomic update of verified, verified_by, verified_at)
    - _Requirements: 9.5, 3.1, 3.2, 3.3, 3.5_

  - [ ]* 12.2 Write unit tests for API response format
    - Test that program responses include source_evidence, verification, and extraction_version
    - Test backward compatibility: old records without new fields return defaults
    - Test verification update endpoint atomically sets all verification fields
    - _Requirements: 9.5, 3.1, 3.2, 3.3, 3.5_

- [x] 13. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- The pipeline uses Python with pytest for testing and Hypothesis for property-based tests
- All new modules are placed in `backend/scraper/` (pipeline modules) or `backend/scripts/` (tooling)
- MongoDB operations use the existing Motor async driver

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3", "2.1", "3.1", "4.1"] },
    { "id": 2, "tasks": ["2.2", "2.3", "3.2", "3.3", "4.2"] },
    { "id": 3, "tasks": ["6.1", "7.1", "10.1", "11.1", "11.2"] },
    { "id": 4, "tasks": ["6.2", "7.2", "7.3", "11.3", "11.4"] },
    { "id": 5, "tasks": ["8.1"] },
    { "id": 6, "tasks": ["8.2", "8.3", "12.1"] },
    { "id": 7, "tasks": ["12.2"] }
  ]
}
```
