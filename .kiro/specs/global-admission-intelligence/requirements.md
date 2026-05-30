# Requirements Document

## Introduction

The Global Admission Intelligence Platform is a centralized system that continuously monitors university admissions worldwide, converts scattered eligibility and application information into structured searchable intelligence, and helps students discover opportunities, track deadlines, and make informed study-abroad decisions. The MVP targets 5 universities (IIT Jodhpur, IIT Bombay, TUM, RWTH Aachen, University of Manchester) covering approximately 20 programs, with a FastAPI backend, Next.js frontend, MongoDB database, and Playwright-based scraping with LLM extraction fallback.

## Glossary

- **Platform**: The Global Admission Intelligence Platform system as a whole
- **Scraper**: The subsystem responsible for fetching university web pages using Playwright, extracting text with BeautifulSoup, and producing structured data via regex rules with LLM fallback
- **Search_Engine**: The subsystem that indexes structured program data using MongoDB Text Search and serves search and filter queries via the FastAPI backend
- **Feed_Service**: The subsystem that tracks and surfaces newly opened admissions and deadline changes
- **Program_Record**: A structured data object representing a single academic program's admission information including university details, requirements, fees, deadlines, and source links
- **Admission_Status**: The current state of a program's application window, one of: OPEN, CLOSED, UPCOMING, or EXTENDED
- **Content_Hash**: A hash digest of a monitored page's content used to detect changes without re-extraction
- **Student**: An end-user of the platform searching for admission information
- **Operator**: A platform administrator who manages scraper configurations and seed data
- **Seed_File**: A JSON configuration file (universities.json) containing the list of university URLs and metadata to be scraped
- **Update_Record**: A structured data object in the updates collection tracking changes such as deadline_changed, status_changed, or new_intake
- **Feed_Item**: A structured data object in the feed collection representing a homepage feed entry for newly opened admissions or deadline updates

## Requirements

### Requirement 1: Web Page Scraping

**User Story:** As a Student, I want the platform to automatically fetch and parse university admission pages, so that I always have up-to-date structured information without manually visiting each site.

#### Acceptance Criteria

1. THE Scraper SHALL fetch rendered HTML from each configured university admission page using Playwright
2. WHEN the Scraper fetches a page, THE Scraper SHALL extract text content from the rendered HTML using BeautifulSoup
3. THE Scraper SHALL attempt to extract structured data from page text using regex rules before falling back to LLM-based extraction
4. IF the Scraper fails to access a university page, THEN THE Scraper SHALL log the failure with the university name, URL, timestamp, and error details
5. THE Scraper SHALL load target university URLs and metadata from the Seed_File (universities.json)

### Requirement 2: Change Detection

**User Story:** As an Operator, I want the system to detect page changes using content hashing before invoking extraction, so that unnecessary processing is avoided.

#### Acceptance Criteria

1. WHEN the Scraper fetches a page, THE Scraper SHALL compute a Content_Hash from the page body content
2. THE Scraper SHALL store the Content_Hash alongside the source URL and fetch timestamp in the program metadata
3. WHEN the computed Content_Hash differs from the stored Content_Hash for a page, THE Scraper SHALL trigger re-extraction for that page
4. WHEN the computed Content_Hash matches the stored Content_Hash, THE Scraper SHALL skip extraction and record the check timestamp

### Requirement 3: Admission Data Extraction

**User Story:** As a Student, I want admission requirements to be automatically extracted and structured from university pages, so that I can compare programs without reading through scattered web content.

#### Acceptance Criteria

1. WHEN the Scraper processes a page, THE Scraper SHALL produce a Program_Record containing university fields: name, short_name, country, city, and website URL
2. THE Scraper SHALL extract program fields: program_name, degree_type, department, Admission_Status, and intake term
3. THE Scraper SHALL extract date fields: application_open_date, application_deadline, and decision_date
4. THE Scraper SHALL extract requirement fields: ielts_required, ielts_score, toefl_required, toefl_score, gre_required, minimum_gpa, lor_count, sop_required, and work_experience_required
5. THE Scraper SHALL extract finance fields: application_fee with currency and tuition_fee with currency
6. THE Scraper SHALL extract link fields: program_page URL, admission_page URL, and apply_link URL
7. IF the Scraper cannot determine a field value from the source content, THEN THE Scraper SHALL leave the field empty or null rather than guessing

### Requirement 4: Data Validation

**User Story:** As an Operator, I want extracted data to be validated before storage, so that only well-formed records enter the database.

#### Acceptance Criteria

1. THE Scraper SHALL validate that extracted dates conform to a valid date format (YYYY-MM-DD)
2. THE Scraper SHALL validate that extracted scores (IELTS, TOEFL, GPA) fall within expected numeric ranges
3. THE Scraper SHALL validate that extracted fees are non-negative numeric values
4. IF validation fails for a field, THEN THE Scraper SHALL log the validation error and set the field to null in the Program_Record

### Requirement 5: MongoDB Storage

**User Story:** As an Operator, I want program data stored in MongoDB with proper collections and indexes, so that searching and filtering are efficient.

#### Acceptance Criteria

1. THE Platform SHALL store university data in a dedicated "universities" collection in MongoDB
2. THE Platform SHALL store program data in a dedicated "programs" collection in MongoDB with a reference to the university via university_id
3. THE Platform SHALL store change tracking data in a dedicated "updates" collection in MongoDB
4. THE Platform SHALL store homepage feed data in a dedicated "feed" collection in MongoDB
5. THE Platform SHALL create text search indexes on program_name, university_name, country, department, and degree_type fields in the programs collection
6. THE Platform SHALL create filter indexes on country, degree_type, requirements.ielts_score, requirements.gre_required, and finance.tuition_fee fields

### Requirement 6: Global Search

**User Story:** As a Student, I want to search across all programs by university name, country, department, degree type, or program name, so that I can quickly find relevant opportunities.

#### Acceptance Criteria

1. WHEN a Student submits a search query, THE Search_Engine SHALL return matching Program_Records ranked by relevance using MongoDB Text Search
2. THE Search_Engine SHALL support searching across university_name, country, department, degree_type, and program_name fields
3. WHEN no results match the query, THE Search_Engine SHALL return an empty result set
4. THE Search_Engine SHALL return search results within 2 seconds for queries against the programs collection

### Requirement 7: Filtering

**User Story:** As a Student, I want to filter search results by country, degree type, IELTS score, GRE requirement, and tuition range, so that I can narrow down programs matching my profile.

#### Acceptance Criteria

1. THE Search_Engine SHALL support filtering results by country
2. THE Search_Engine SHALL support filtering results by degree_type
3. THE Search_Engine SHALL support filtering results by maximum IELTS score (returning programs where ielts_score is at or below the specified value)
4. THE Search_Engine SHALL support filtering results by GRE requirement (required or not required)
5. THE Search_Engine SHALL support filtering results by tuition fee range with minimum and maximum bounds
6. WHEN multiple filters are applied simultaneously, THE Search_Engine SHALL return only Program_Records satisfying all active filters

### Requirement 8: Program Details Display

**User Story:** As a Student, I want a dedicated page for each program showing all requirements, fees, deadlines, and source links, so that I have a complete view of what is needed to apply.

#### Acceptance Criteria

1. WHEN a Student navigates to a program detail page, THE Platform SHALL display the university name, country, city, and website link
2. WHEN a Student navigates to a program detail page, THE Platform SHALL display the program name, degree type, department, intake, and Admission_Status
3. WHEN a Student navigates to a program detail page, THE Platform SHALL display all requirement fields: IELTS score, TOEFL score, GRE requirement, minimum GPA, LOR count, SOP requirement, and work experience requirement
4. WHEN a Student navigates to a program detail page, THE Platform SHALL display application fee and tuition fee with their respective currencies
5. WHEN a Student navigates to a program detail page, THE Platform SHALL display application open date, application deadline, and decision date
6. WHEN a Student navigates to a program detail page, THE Platform SHALL display clickable links to the program page, admission page, and application portal
7. WHEN a Student navigates to a program detail page, THE Platform SHALL display the date the Program_Record was last updated

### Requirement 9: Admission Status Tracking

**User Story:** As a Student, I want to see the current admission status of each program (OPEN, CLOSED, UPCOMING, or EXTENDED), so that I know which programs are currently accepting applications.

#### Acceptance Criteria

1. THE Platform SHALL assign each Program_Record an Admission_Status of OPEN, CLOSED, UPCOMING, or EXTENDED
2. WHEN the Scraper detects a status change for a program, THE Platform SHALL update the Admission_Status in the programs collection
3. WHEN the Scraper detects a status change, THE Platform SHALL create an Update_Record with the previous status, new status, program_id, and timestamp

### Requirement 10: New Openings Feed

**User Story:** As a Student, I want a feed showing newly opened admissions and recent deadline updates, so that I can act quickly on new opportunities.

#### Acceptance Criteria

1. WHEN a program's Admission_Status changes to OPEN, THE Feed_Service SHALL create a Feed_Item in the feed collection
2. WHEN a program's application_deadline changes, THE Feed_Service SHALL create a Feed_Item with the old and new deadline values
3. THE Feed_Service SHALL return feed entries in reverse chronological order (newest first)
4. THE Platform SHALL retain Feed_Items for at least 30 days

### Requirement 11: API Endpoints

**User Story:** As a Student using the frontend application, I want well-defined API endpoints for search, program details, feed, updates, and university listing, so that the interface loads data reliably.

#### Acceptance Criteria

1. THE Platform SHALL expose a GET /search endpoint accepting query parameter (q) and filter parameters (country, degree, ielts_max, gre_required, tuition_min, tuition_max) and returning a list of matching Program_Records
2. THE Platform SHALL expose a GET /program/{id} endpoint returning the full Program_Record for the specified program
3. THE Platform SHALL expose a GET /feed endpoint returning the latest Feed_Items in reverse chronological order
4. THE Platform SHALL expose a GET /updates endpoint returning the latest Update_Records
5. THE Platform SHALL expose a GET /universities endpoint returning the list of all monitored universities
6. THE Platform SHALL expose a GET /health endpoint returning the service health status
7. IF a requested program ID does not exist, THEN THE Platform SHALL return an HTTP 404 response with a descriptive error message

### Requirement 12: Frontend Pages

**User Story:** As a Student, I want a web interface with a search page, program details page, and feed page, so that I can browse and discover programs visually.

#### Acceptance Criteria

1. THE Platform SHALL provide a Home page with a prominent search bar and a feed of recent openings
2. THE Platform SHALL provide a Search Results page displaying matching programs with filter controls for country, degree, IELTS score, GRE requirement, and tuition range
3. THE Platform SHALL provide a Program Details page rendering all fields from the GET /program/{id} response
4. THE Platform SHALL provide a Feed page rendering entries from the GET /feed and GET /updates endpoints
5. THE Platform SHALL render all pages in a responsive layout suitable for desktop and mobile viewports

### Requirement 13: Initial Dataset Seeding

**User Story:** As an Operator, I want the system to start with a curated set of 5 universities and approximately 20 programs, so that the MVP has meaningful data from day one.

#### Acceptance Criteria

1. THE Scraper SHALL be pre-configured with admission page URLs in the Seed_File for: IIT Jodhpur, IIT Bombay, Technical University of Munich, RWTH Aachen University, and University of Manchester
2. THE Platform SHALL contain at least 20 Program_Records after the initial seeding run completes
3. WHEN the initial seeding run completes, THE Scraper SHALL log the count of successfully extracted Program_Records and any extraction failures

### Requirement 14: Deployment

**User Story:** As an Operator, I want the backend deployed on Render free tier and the frontend on Vercel free tier, so that the MVP runs at zero hosting cost.

#### Acceptance Criteria

1. THE Platform SHALL deploy the FastAPI backend to Render free tier
2. THE Platform SHALL deploy the Next.js frontend to Vercel free tier
3. THE Platform SHALL use MongoDB Atlas free tier for the database
4. THE Platform SHALL function correctly within the resource limits of Render free tier, Vercel free tier, and MongoDB Atlas free tier
