# Requirements Document

## Introduction

Phase 1 Dataset Expansion enhances the Global Admission Intelligence Platform from a 5-university prototype to a 10-university production-quality dataset. The focus is on data quality over quantity: expanding to 10 universities with 2-3 curated program URLs each (20-30 total), adding source evidence to every extracted field, introducing verification tracking, storing raw page snapshots for re-extraction, upgrading the extraction pipeline to use markdown conversion with LLM extraction (replacing regex-first), and validating 90%+ extraction accuracy before further scaling. The existing MongoDB Atlas, FastAPI backend, Next.js frontend, and Playwright-based scraping infrastructure remain unchanged.

**Future consideration (not in Phase 1 scope):** A program discovery layer that automatically finds new program URLs from university listing pages. Phase 1 assumes URLs are manually curated in the Seed_File, but the snapshots and extraction_logs collections are designed to support automated discovery in later phases.

## Glossary

- **Platform**: The Global Admission Intelligence Platform system as a whole
- **Scraper**: The subsystem responsible for fetching university web pages using Playwright, converting to markdown, and producing structured data via LLM extraction
- **Extraction_Pipeline**: The processing chain: Playwright fetch → Snapshot storage → Markdown Conversion → LLM Extraction → Validation → MongoDB storage
- **Source_Evidence**: A structured object attached to each extracted field containing the extracted value, the exact source text from the page, the source URL, and a confidence score between 0 and 1
- **Confidence_Score**: A numeric value between 0 and 1 representing the extraction system's certainty that a field value is correct
- **Verification_Record**: Metadata attached to a Program_Record indicating whether the record has been manually verified, by whom, when, and the overall extraction confidence
- **Snapshot**: A stored copy of a scraped page containing the URL, content hash, raw HTML, markdown conversion, and scrape timestamp
- **Markdown_Converter**: The subsystem that converts raw HTML into clean markdown text suitable for LLM extraction, removing navigation noise and boilerplate
- **Extraction_Log**: A record of a single LLM extraction attempt containing the URL, prompt sent, raw LLM response, any errors, and execution time
- **Accuracy_Report**: A structured summary of extraction accuracy per field across all processed pages, comparing extracted values against ground truth
- **Program_Record**: A structured data object representing a single academic program's admission information including university details, requirements, fees, deadlines, source evidence, verification metadata, and extraction version
- **Extraction_Version**: A version identifier (e.g., "v1.0") attached to each Program_Record indicating which extraction prompt and pipeline version produced the data
- **Seed_File**: A JSON configuration file (universities.json) containing the list of university URLs and metadata to be scraped
- **Operator**: A platform administrator who manages scraper configurations, verifies extracted data, and monitors accuracy
- **Student**: An end-user of the platform searching for admission information

## Requirements

### Requirement 1: University Dataset Expansion

**User Story:** As an Operator, I want the seed file expanded to 10 universities with 2-3 quality program URLs each, so that the platform covers programs across India, Germany, UK, and USA with reliable source pages.

#### Acceptance Criteria

1. THE Seed_File SHALL contain entries for the following 10 universities: IIT Jodhpur, IIT Bombay, IIT Madras, Technical University of Munich, RWTH Aachen University, University of Manchester, University of Leeds, Arizona State University, UT Dallas, and Northeastern University
2. THE Seed_File SHALL contain between 2 and 3 admission page URLs per university, totaling between 20 and 30 URLs across all universities
3. WHEN the Operator adds a URL to the Seed_File, THE Seed_File SHALL include only URLs that resolve to pages containing structured admission information for a specific graduate program
4. THE Seed_File SHALL include universities from at least 4 countries: India, Germany, United Kingdom, and United States

### Requirement 2: Source Evidence for Extracted Fields

**User Story:** As a Student, I want every extracted data point to include the exact source text and page URL it came from, so that I can verify the information and trust the platform's data.

#### Acceptance Criteria

1. WHEN the Extraction_Pipeline extracts a field value, THE Extraction_Pipeline SHALL produce a Source_Evidence object containing: the extracted value, the source_text (exact text from the page supporting the value), the source_url, and a Confidence_Score between 0 and 1
2. THE Platform SHALL store Source_Evidence for each extractable field in the Program_Record including: IELTS score, TOEFL score, GRE requirement, minimum GPA, application fee, tuition fee, application deadline, application open date, and admission_status
3. WHEN the Extraction_Pipeline cannot locate supporting text for a field, THE Extraction_Pipeline SHALL set the source_text to null and assign a Confidence_Score of 0
4. THE Extraction_Pipeline SHALL compute the Confidence_Score based on the clarity and specificity of the source text, where scores above 0.8 indicate high confidence and scores below 0.5 indicate low confidence

### Requirement 3: Verification Tracking

**User Story:** As an Operator, I want each program record to track whether it has been manually verified, so that I can measure and improve data accuracy over time.

#### Acceptance Criteria

1. THE Platform SHALL store a verified field (boolean, default false) on each Program_Record indicating whether the record has been manually checked
2. THE Platform SHALL store a verified_by field (string or null) on each Program_Record containing the identifier of the Operator who verified the record
3. THE Platform SHALL store a verified_at field (ISO 8601 timestamp or null) on each Program_Record recording when verification occurred
4. THE Platform SHALL store an overall_confidence field (float between 0 and 1) on each Program_Record representing the aggregate extraction confidence across all fields
5. WHEN an Operator marks a Program_Record as verified, THE Platform SHALL update the verified, verified_by, and verified_at fields atomically

### Requirement 4: Page Snapshots Collection

**User Story:** As an Operator, I want raw HTML and markdown conversions stored for each scraped page, so that I can re-extract data without re-scraping and debug extraction issues.

#### Acceptance Criteria

1. WHEN the Scraper fetches a page, THE Platform SHALL store a Snapshot document in a dedicated "snapshots" collection in MongoDB
2. THE Snapshot document SHALL contain: the page URL, a content_hash (SHA-256 of the HTML), the raw HTML content, the markdown conversion of the HTML, and a scraped_at timestamp
3. WHEN the Scraper fetches a page whose content_hash matches the most recent Snapshot for that URL, THE Platform SHALL skip creating a duplicate Snapshot
4. THE Platform SHALL retain Snapshots indefinitely to support historical re-extraction

### Requirement 5: Extraction Logs Collection

**User Story:** As an Operator, I want every LLM extraction attempt logged with the prompt, raw response, errors, and execution time, so that I can debug extraction failures and compare prompt versions.

#### Acceptance Criteria

1. WHEN the Extraction_Pipeline sends a request to the LLM, THE Platform SHALL store an Extraction_Log document in a dedicated "extraction_logs" collection in MongoDB
2. THE Extraction_Log document SHALL contain: the source URL, the prompt sent to the LLM, the raw LLM response (full JSON), any error messages, the execution time in milliseconds, the Extraction_Version, and a timestamp
3. IF the LLM extraction fails, THEN THE Extraction_Log SHALL record the error type and error message alongside the prompt that was sent
4. THE Platform SHALL retain Extraction_Logs indefinitely to support prompt improvement analysis and accuracy comparison across versions

### Requirement 6: Markdown-Based LLM Extraction Pipeline

**User Story:** As an Operator, I want the extraction pipeline to convert HTML to markdown before sending to the LLM, so that extraction accuracy improves on messy real-world university pages.

#### Acceptance Criteria

1. WHEN the Scraper fetches a page, THE Markdown_Converter SHALL convert the raw HTML into clean markdown text, preserving headings, lists, tables, and links while removing navigation, footers, and boilerplate elements
2. THE Extraction_Pipeline SHALL send the markdown text (not raw HTML or plain text) to the LLM for structured data extraction
3. THE Extraction_Pipeline SHALL use the LLM as the primary extraction method, replacing the regex-first approach used in the previous version
4. THE Extraction_Pipeline SHALL instruct the LLM to return Source_Evidence for each extracted field, including the exact source text from the markdown that supports the extracted value
5. IF the LLM extraction fails or returns an empty result, THEN THE Extraction_Pipeline SHALL log the failure with the URL, university name, and error details

### Requirement 7: Extraction Accuracy Validation

**User Story:** As an Operator, I want to measure extraction accuracy against real university pages, so that I can confirm the pipeline meets the 90% accuracy target before scaling further.

#### Acceptance Criteria

1. WHEN the Operator runs the accuracy validation, THE Platform SHALL compare each extracted Program_Record against manually verified ground truth for the following fields: program_name, degree_type, IELTS score, TOEFL score, GRE requirement, minimum GPA, tuition fee, application fee, application deadline, and application open date
2. THE Platform SHALL compute per-field accuracy as the ratio of correctly extracted values to total expected values across all validated records
3. THE Platform SHALL compute overall extraction accuracy as the ratio of total correct fields to total expected fields across all validated records
4. THE Platform SHALL generate an Accuracy_Report summarizing per-field accuracy, overall accuracy, and listing each incorrect extraction with the expected and actual values
5. THE Platform SHALL target an overall extraction accuracy of 90% or higher before the dataset is considered production-ready
6. WHEN overall extraction accuracy falls below 90%, THE Accuracy_Report SHALL flag the result as below target and list the fields with the lowest accuracy

### Requirement 8: Field Validation

**User Story:** As an Operator, I want extracted fields validated against known ranges and formats before storage, so that invalid or garbage data is rejected and does not pollute the database.

#### Acceptance Criteria

1. THE Extraction_Pipeline SHALL validate that IELTS scores fall within the range 0 to 9 (inclusive)
2. THE Extraction_Pipeline SHALL validate that TOEFL scores fall within the range 0 to 120 (inclusive)
3. THE Extraction_Pipeline SHALL validate that GPA values fall within the range 0 to 4.0 (inclusive)
4. THE Extraction_Pipeline SHALL validate that fee amounts (application fee and tuition fee) are non-negative numeric values
5. THE Extraction_Pipeline SHALL validate that date fields (application_deadline, application_open_date, decision_date) conform to a valid date format (YYYY-MM-DD) and represent a real calendar date
6. THE Extraction_Pipeline SHALL validate that admission_status is one of: OPEN, CLOSED, UPCOMING, or EXTENDED
7. IF validation fails for a field, THEN THE Extraction_Pipeline SHALL set the field value to null in the Program_Record and log the validation error with the field name, invalid value, and expected range

### Requirement 9: Updated Program Record Schema

**User Story:** As a Student, I want program records to include source evidence, verification metadata, and extraction version alongside the existing admission data, so that I can assess data trustworthiness and track improvements.

#### Acceptance Criteria

1. THE Platform SHALL extend the Program_Record schema to include a source_evidence object containing Source_Evidence for each extractable field
2. THE Platform SHALL extend the Program_Record schema to include verification fields: verified (boolean), verified_by (string or null), verified_at (timestamp or null), and overall_confidence (float)
3. THE Platform SHALL extend the Program_Record schema to include an extraction_version field (string) identifying which pipeline and prompt version produced the extraction
4. THE Platform SHALL maintain backward compatibility with existing Program_Records by treating missing source_evidence, verification, and extraction_version fields as null or default values
5. WHEN the Platform serves a Program_Record via the API, THE Platform SHALL include source_evidence, verification fields, and extraction_version in the response

### Requirement 10: Extraction Pipeline Execution Order

**User Story:** As an Operator, I want the pipeline to follow a defined execution order (Fetch → Snapshot → Markdown → Extract → Validate → Store), so that each stage has the correct inputs and failures are isolated.

#### Acceptance Criteria

1. THE Extraction_Pipeline SHALL execute stages in the following order: Playwright fetch, Snapshot storage, Markdown conversion, LLM extraction with Source_Evidence, field validation, and MongoDB storage
2. WHEN a stage fails, THE Extraction_Pipeline SHALL log the failure with the stage name, URL, and error details, and skip subsequent stages for that URL
3. THE Extraction_Pipeline SHALL continue processing remaining URLs after a failure on any single URL
4. WHEN the Extraction_Pipeline completes a run, THE Extraction_Pipeline SHALL log the total count of successfully processed URLs and failed URLs

### Requirement 11: MongoDB Collections Structure

**User Story:** As an Operator, I want a clear collection structure in MongoDB covering all data needs for Phase 1, so that data is organized and queryable.

#### Acceptance Criteria

1. THE Platform SHALL maintain the following MongoDB collections after Phase 1: universities, programs, snapshots, updates, feed, and extraction_logs
2. THE Platform SHALL create an index on the snapshots collection for the url and scraped_at fields to support efficient lookup of the latest snapshot per URL
3. THE Platform SHALL create an index on the extraction_logs collection for the url and timestamp fields to support chronological log retrieval
4. THE Platform SHALL store all new collections in the existing MongoDB Atlas cluster without requiring infrastructure changes

