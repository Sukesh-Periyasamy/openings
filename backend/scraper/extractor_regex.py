"""Regex-based data extractor for university admission pages.

Applies regex patterns to extract structured fields from page text content.
Returns a dict matching the ProgramRecord schema or None if critical fields
(program_name) cannot be matched.
"""

import re
from typing import Optional


# --- Regex Patterns ---

# Dates in YYYY-MM-DD format
DATE_PATTERN = re.compile(r"\b(\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01]))\b")

# IELTS score (e.g., "IELTS 6.5", "IELTS: 7.0", "IELTS score of 6.5")
IELTS_PATTERN = re.compile(
    r"IELTS[:\s]*(?:score\s*(?:of\s*)?)?(\d(?:\.\d)?)", re.IGNORECASE
)

# TOEFL score (e.g., "TOEFL 88", "TOEFL: 100", "TOEFL iBT score of 90", "TOEFL iBT: 88")
TOEFL_PATTERN = re.compile(
    r"TOEFL[:\s]*(?:iBT[:\s]*)?\s*(?:score\s*(?:of\s*)?)?(\d{2,3})", re.IGNORECASE
)

# GPA (e.g., "GPA 3.0", "GPA: 3.5", "minimum GPA of 3.0", "GPA of 3.0/4.0")
GPA_PATTERN = re.compile(
    r"(?:minimum\s+)?GPA[:\s]*(?:of\s*)?(\d\.\d+)(?:\s*/\s*4\.0)?", re.IGNORECASE
)

# Fees with currency (e.g., "€300", "$50", "EUR 300", "USD 1,500", "£9,250")
FEE_PATTERN = re.compile(
    r"(?:(\$|€|£|USD|EUR|GBP|INR)\s*)([\d,]+(?:\.\d{2})?)"
    r"|"
    r"([\d,]+(?:\.\d{2})?)\s*(USD|EUR|GBP|INR|\$|€|£)",
    re.IGNORECASE,
)

# Degree types
DEGREE_PATTERN = re.compile(
    r"\b(M\.?Sc\.?|M\.?A\.?|M\.?Eng\.?|M\.?Tech\.?|M\.?Phil\.?"
    r"|Ph\.?D\.?|MBA|B\.?Sc\.?|B\.?A\.?|B\.?Eng\.?|B\.?Tech\.?"
    r"|Masters?|Bachelor(?:'?s)?|Doctorate)\b",
    re.IGNORECASE,
)

# Program names (e.g., "M.Sc. Computer Science", "Master of Science in Data Analytics")
PROGRAM_NAME_PATTERN = re.compile(
    r"(?:M\.?Sc\.?|M\.?A\.?|M\.?Eng\.?|M\.?Tech\.?|M\.?Phil\.?"
    r"|Ph\.?D\.?|MBA|B\.?Sc\.?|B\.?A\.?|B\.?Eng\.?|B\.?Tech\.?"
    r"|Master(?:\s+of\s+\w+)?|Bachelor(?:\s+of\s+\w+)?)"
    r"(?:\s+(?:in|of))?\s+"
    r"([\w\s&,\-]+?)(?:\s*[\(\|\n\r\.]|$)",
    re.IGNORECASE,
)

# Full program name including degree prefix
FULL_PROGRAM_PATTERN = re.compile(
    r"((?:M\.?Sc\.?|M\.?A\.?|M\.?Eng\.?|M\.?Tech\.?|M\.?Phil\.?"
    r"|Ph\.?D\.?|MBA|B\.?Sc\.?|B\.?A\.?|B\.?Eng\.?|B\.?Tech\.?"
    r"|Master(?:\s+of\s+\w+)?|Bachelor(?:\s+of\s+\w+)?)"
    r"(?:\s+(?:in|of))?\s+"
    r"[\w\s&,\-]+?)(?:\s*[\(\|\n\r\.]|$)",
    re.IGNORECASE,
)

# Admission status keywords
STATUS_PATTERNS = {
    "OPEN": re.compile(
        r"\b(?:now\s+)?(?:accepting|open\s+for)\s+applications?\b"
        r"|\badmissions?\s+open\b"
        r"|\bapplications?\s+(?:are\s+)?open\b"
        r"|\bapply\s+now\b",
        re.IGNORECASE,
    ),
    "CLOSED": re.compile(
        r"\badmissions?\s+closed\b"
        r"|\bapplications?\s+(?:are\s+)?closed\b"
        r"|\bdeadline\s+passed\b"
        r"|\bno\s+longer\s+accepting\b",
        re.IGNORECASE,
    ),
    "UPCOMING": re.compile(
        r"\bupcoming\s+admissions?\b"
        r"|\bapplications?\s+(?:will\s+)?open\s+soon\b"
        r"|\bcoming\s+soon\b",
        re.IGNORECASE,
    ),
    "EXTENDED": re.compile(
        r"\bdeadline\s+extended\b"
        r"|\bextended\s+deadline\b"
        r"|\bapplication\s+(?:period\s+)?extended\b",
        re.IGNORECASE,
    ),
}

# Intake/semester patterns (e.g., "Winter 2025", "Fall 2024", "Spring Semester 2025")
INTAKE_PATTERN = re.compile(
    r"\b((?:Winter|Summer|Fall|Spring|Autumn)\s*(?:Semester\s*)?\d{4})\b",
    re.IGNORECASE,
)

# GRE requirement
GRE_REQUIRED_PATTERN = re.compile(
    r"\bGRE\s+(?:is\s+)?required\b|\bGRE\s+scores?\s+(?:are\s+)?(?:required|mandatory)\b",
    re.IGNORECASE,
)
GRE_NOT_REQUIRED_PATTERN = re.compile(
    r"\bGRE\s+(?:is\s+)?not\s+required\b|\bno\s+GRE\b|\bwithout\s+GRE\b|\bGRE\s+(?:is\s+)?not\s+needed\b|\bno\s+GRE\s+required\b",
    re.IGNORECASE,
)

# LOR count (e.g., "2 letters of recommendation", "3 LORs")
LOR_PATTERN = re.compile(
    r"(\d)\s*(?:letters?\s+of\s+recommendation|LORs?|references?)", re.IGNORECASE
)

# SOP requirement
SOP_PATTERN = re.compile(
    r"\b(?:statement\s+of\s+purpose|SOP|personal\s+statement)\s+(?:is\s+)?required\b"
    r"|\brequired.*?(?:statement\s+of\s+purpose|SOP|personal\s+statement)\b",
    re.IGNORECASE,
)

# Work experience
WORK_EXP_REQUIRED_PATTERN = re.compile(
    r"\bwork\s+experience\s+(?:is\s+)?required\b"
    r"|\brequires?\s+(?:[\w\s]+\s+)?work\s+experience\b"
    r"|\brequires?\s+\d+\s+years?\s+(?:of\s+)?(?:work\s+)?experience\b"
    r"|\bminimum\s+\d+\s+years?\s+(?:of\s+)?(?:work\s+)?experience\b"
    r"|\b\d+\s+years?\s+(?:of\s+)?work\s+experience\s+(?:is\s+)?required\b",
    re.IGNORECASE,
)

# Department patterns
DEPARTMENT_PATTERN = re.compile(
    r"\b(?:Department|School|Faculty|Institute)\s+of\s+([\w\s&,\-]+?)(?:\s+at\b|\s*[\(\|\n\r\.,;]|$)",
    re.IGNORECASE,
)

# URL patterns
URL_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)


# --- Currency normalization ---

CURRENCY_MAP = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "usd": "USD",
    "eur": "EUR",
    "gbp": "GBP",
    "inr": "INR",
}


def _normalize_currency(symbol: str) -> str:
    """Normalize currency symbol to 3-letter code."""
    return CURRENCY_MAP.get(symbol.lower(), symbol.upper())


def _parse_fee_amount(amount_str: str) -> float:
    """Parse fee amount string, removing commas."""
    return float(amount_str.replace(",", ""))


# --- Degree type normalization ---

DEGREE_TYPE_MAP = {
    "msc": "Masters",
    "m.sc": "Masters",
    "m.sc.": "Masters",
    "ma": "Masters",
    "m.a": "Masters",
    "m.a.": "Masters",
    "meng": "Masters",
    "m.eng": "Masters",
    "m.eng.": "Masters",
    "mtech": "Masters",
    "m.tech": "Masters",
    "m.tech.": "Masters",
    "mphil": "Masters",
    "m.phil": "Masters",
    "m.phil.": "Masters",
    "mba": "Masters",
    "masters": "Masters",
    "master": "Masters",
    "phd": "Doctorate",
    "ph.d": "Doctorate",
    "ph.d.": "Doctorate",
    "doctorate": "Doctorate",
    "bsc": "Bachelors",
    "b.sc": "Bachelors",
    "b.sc.": "Bachelors",
    "ba": "Bachelors",
    "b.a": "Bachelors",
    "b.a.": "Bachelors",
    "beng": "Bachelors",
    "b.eng": "Bachelors",
    "b.eng.": "Bachelors",
    "btech": "Bachelors",
    "b.tech": "Bachelors",
    "b.tech.": "Bachelors",
    "bachelors": "Bachelors",
    "bachelor": "Bachelors",
    "bachelor's": "Bachelors",
}


def _normalize_degree_type(raw: str) -> str:
    """Normalize degree type string to standard category."""
    key = raw.lower().strip().rstrip(".")
    return DEGREE_TYPE_MAP.get(key, raw)


# --- Main extraction function ---


def extract_with_regex(text: str, university_config: dict) -> Optional[dict]:
    """Extract structured admission data from page text using regex patterns.

    Args:
        text: Plain text content extracted from a university admission page.
        university_config: Dict from universities.json with keys:
            name, short_name, country, city, website, admission_urls.

    Returns:
        A dict matching the ProgramRecord schema structure, or None if
        the program_name cannot be extracted (critical field).
    """
    if not text or not text.strip():
        return None

    # Extract program name (critical field)
    program_name = _extract_program_name(text)
    if not program_name:
        return None

    # Extract degree type
    degree_type = _extract_degree_type(text)

    # Extract department
    department = _extract_department(text)

    # Extract admission status
    admission_status = _extract_admission_status(text)

    # Extract intake
    intake = _extract_intake(text)

    # Extract dates
    dates = _extract_dates(text)

    # Extract requirements
    requirements = _extract_requirements(text)

    # Extract finance
    finance = _extract_finance(text)

    # Extract links
    links = _extract_links(text, university_config)

    # Build result dict matching ProgramRecord structure
    result = {
        "university_name": university_config.get("name"),
        "university_short_name": university_config.get("short_name"),
        "country": university_config.get("country"),
        "city": university_config.get("city"),
        "website": university_config.get("website"),
        "program_name": program_name,
        "degree_type": degree_type,
        "department": department,
        "admission_status": admission_status,
        "intake": intake,
        "dates": dates,
        "requirements": requirements,
        "finance": finance,
        "links": links,
    }

    return result


def _extract_program_name(text: str) -> Optional[str]:
    """Extract program name from text."""
    match = FULL_PROGRAM_PATTERN.search(text)
    if match:
        name = match.group(1).strip()
        # Clean up trailing whitespace and common artifacts
        name = re.sub(r"\s+", " ", name).strip()
        if len(name) > 5:  # Avoid very short false positives
            return name

    # Fallback: look for "Program:" or "Course:" labels (must have colon)
    label_match = re.search(
        r"(?:Program|Course|Programme):\s*([^\n\r]+)", text, re.IGNORECASE
    )
    if label_match:
        name = label_match.group(1).strip()
        if len(name) > 3:
            return name

    return None


def _extract_degree_type(text: str) -> Optional[str]:
    """Extract and normalize degree type."""
    match = DEGREE_PATTERN.search(text)
    if match:
        return _normalize_degree_type(match.group(1))
    return None


def _extract_department(text: str) -> Optional[str]:
    """Extract department name."""
    match = DEPARTMENT_PATTERN.search(text)
    if match:
        dept = match.group(1).strip()
        # Clean up and limit length
        dept = re.sub(r"\s+", " ", dept).strip()
        if len(dept) > 3 and len(dept) < 100:
            return dept
    return None


def _extract_admission_status(text: str) -> str:
    """Extract admission status from text. Defaults to UPCOMING if unclear."""
    for status, pattern in STATUS_PATTERNS.items():
        if pattern.search(text):
            return status
    return "UPCOMING"


def _extract_intake(text: str) -> Optional[str]:
    """Extract intake/semester information."""
    match = INTAKE_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return None


def _extract_dates(text: str) -> dict:
    """Extract date fields from text.

    Looks for dates in YYYY-MM-DD format and attempts to associate them
    with deadline, open date, or decision date based on context.
    """
    result = {
        "application_open_date": None,
        "application_deadline": None,
        "decision_date": None,
    }

    # Use finditer to get match positions directly
    matches = list(DATE_PATTERN.finditer(text))
    if not matches:
        return result

    for match in matches:
        date_str = match.group(1)
        idx = match.start()
        # Look at the line containing the date for context
        line_start = text.rfind("\n", 0, idx) + 1
        context = text[line_start:idx].lower()

        if any(
            kw in context
            for kw in ["deadline", "last date", "due date", "submit by", "closes"]
        ):
            if not result["application_deadline"]:
                result["application_deadline"] = date_str
        elif any(
            kw in context
            for kw in ["open", "start", "begins", "from"]
        ):
            if not result["application_open_date"]:
                result["application_open_date"] = date_str
        elif any(
            kw in context for kw in ["decision", "result", "outcome", "notification"]
        ):
            if not result["decision_date"]:
                result["decision_date"] = date_str

    # If we found dates but couldn't categorize them, assign first as deadline
    if matches and not any(result.values()):
        result["application_deadline"] = matches[0].group(1)

    return result


def _extract_requirements(text: str) -> dict:
    """Extract admission requirement fields."""
    requirements = {
        "ielts_required": None,
        "ielts_score": None,
        "toefl_required": None,
        "toefl_score": None,
        "gre_required": None,
        "minimum_gpa": None,
        "lor_count": None,
        "sop_required": None,
        "work_experience_required": None,
    }

    # IELTS
    ielts_match = IELTS_PATTERN.search(text)
    if ielts_match:
        requirements["ielts_required"] = True
        try:
            requirements["ielts_score"] = float(ielts_match.group(1))
        except (ValueError, TypeError):
            pass
    elif re.search(r"\bIELTS\b", text, re.IGNORECASE):
        requirements["ielts_required"] = True

    # TOEFL
    toefl_match = TOEFL_PATTERN.search(text)
    if toefl_match:
        requirements["toefl_required"] = True
        try:
            requirements["toefl_score"] = int(toefl_match.group(1))
        except (ValueError, TypeError):
            pass
    elif re.search(r"\bTOEFL\b", text, re.IGNORECASE):
        requirements["toefl_required"] = True

    # GRE
    if GRE_NOT_REQUIRED_PATTERN.search(text):
        requirements["gre_required"] = False
    elif GRE_REQUIRED_PATTERN.search(text):
        requirements["gre_required"] = True
    elif re.search(r"\bGRE\b", text):
        # GRE mentioned but unclear if required
        requirements["gre_required"] = None

    # GPA
    gpa_match = GPA_PATTERN.search(text)
    if gpa_match:
        try:
            requirements["minimum_gpa"] = float(gpa_match.group(1))
        except (ValueError, TypeError):
            pass

    # LOR
    lor_match = LOR_PATTERN.search(text)
    if lor_match:
        try:
            requirements["lor_count"] = int(lor_match.group(1))
        except (ValueError, TypeError):
            pass

    # SOP
    if SOP_PATTERN.search(text):
        requirements["sop_required"] = True

    # Work experience
    if WORK_EXP_REQUIRED_PATTERN.search(text):
        requirements["work_experience_required"] = True
    else:
        requirements["work_experience_required"] = None

    return requirements


def _extract_finance(text: str) -> dict:
    """Extract financial information (fees with currency)."""
    finance = {
        "application_fee": None,
        "tuition_fee": None,
    }

    fee_matches = FEE_PATTERN.finditer(text)
    fees_found = []

    for match in fee_matches:
        # Pattern has two alternatives: currency-first or currency-last
        if match.group(1):  # currency symbol first
            currency = _normalize_currency(match.group(1))
            amount = _parse_fee_amount(match.group(2))
        else:  # currency after amount
            currency = _normalize_currency(match.group(4))
            amount = _parse_fee_amount(match.group(3))

        # Find context to determine fee type
        idx = match.start()
        context_start = max(0, idx - 80)
        context = text[context_start:idx].lower()

        fee_entry = {"amount": amount, "currency": currency}

        if any(
            kw in context for kw in ["application fee", "application charge", "apply"]
        ):
            finance["application_fee"] = fee_entry
        elif any(
            kw in context
            for kw in ["tuition", "semester fee", "course fee", "program fee", "fees"]
        ):
            finance["tuition_fee"] = fee_entry
        else:
            fees_found.append(fee_entry)

    # If we found fees but couldn't categorize, assign the largest as tuition
    if fees_found:
        fees_found.sort(key=lambda f: f["amount"], reverse=True)
        if not finance["tuition_fee"]:
            finance["tuition_fee"] = fees_found[0]
        if len(fees_found) > 1 and not finance["application_fee"]:
            finance["application_fee"] = fees_found[-1]

    return finance


def _extract_links(text: str, university_config: dict) -> dict:
    """Extract relevant URLs from text."""
    links = {
        "program_page": None,
        "admission_page": None,
        "apply_link": None,
    }

    urls = URL_PATTERN.findall(text)

    # Set admission_page from university config
    admission_urls = university_config.get("admission_urls", [])
    if admission_urls:
        links["admission_page"] = admission_urls[0]

    for url in urls:
        url_lower = url.lower()
        if any(kw in url_lower for kw in ["apply", "application", "bewerbung"]):
            if not links["apply_link"]:
                links["apply_link"] = url
        elif any(
            kw in url_lower
            for kw in ["program", "programme", "course", "degree", "studium"]
        ):
            if not links["program_page"]:
                links["program_page"] = url

    return links
