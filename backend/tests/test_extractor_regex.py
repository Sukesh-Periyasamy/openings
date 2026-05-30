"""Unit tests for the regex-based data extractor."""

import pytest

from backend.scraper.extractor_regex import extract_with_regex


@pytest.fixture
def sample_university_config():
    """Sample university config matching universities.json structure."""
    return {
        "name": "Technical University of Munich",
        "short_name": "TUM",
        "country": "Germany",
        "city": "Munich",
        "website": "https://www.tum.de",
        "admission_urls": ["https://www.tum.de/en/studies/application"],
    }


class TestExtractWithRegex:
    """Tests for the main extract_with_regex function."""

    def test_returns_none_for_empty_text(self, sample_university_config):
        assert extract_with_regex("", sample_university_config) is None
        assert extract_with_regex("   ", sample_university_config) is None

    def test_returns_none_when_no_program_name(self, sample_university_config):
        text = "Some random text without any program information."
        assert extract_with_regex(text, sample_university_config) is None

    def test_extracts_program_name(self, sample_university_config):
        text = "M.Sc. Computer Science is offered at TUM."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert "Computer Science" in result["program_name"]

    def test_extracts_degree_type(self, sample_university_config):
        text = "The M.Sc. Computer Science program is available."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["degree_type"] == "Masters"

    def test_extracts_phd_degree_type(self, sample_university_config):
        text = "Ph.D. in Machine Learning at the Department of Informatics."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["degree_type"] == "Doctorate"

    def test_extracts_ielts_score(self, sample_university_config):
        text = "M.Sc. Data Science program. IELTS: 6.5 required for admission."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["ielts_required"] is True
        assert result["requirements"]["ielts_score"] == 6.5

    def test_extracts_toefl_score(self, sample_university_config):
        text = "M.Sc. Data Science program. TOEFL iBT score of 88 is required."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["toefl_required"] is True
        assert result["requirements"]["toefl_score"] == 88

    def test_extracts_gpa(self, sample_university_config):
        text = "M.Sc. Computer Science. Minimum GPA of 3.0 required."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["minimum_gpa"] == 3.0

    def test_extracts_gre_required(self, sample_university_config):
        text = "M.Sc. Computer Science. GRE is required for admission."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["gre_required"] is True

    def test_extracts_gre_not_required(self, sample_university_config):
        text = "M.Sc. Computer Science. No GRE needed for this program."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["gre_required"] is False

    def test_extracts_lor_count(self, sample_university_config):
        text = "M.Sc. Computer Science. Submit 2 letters of recommendation."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["lor_count"] == 2

    def test_extracts_sop_required(self, sample_university_config):
        text = "M.Sc. Computer Science. Statement of purpose is required."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["sop_required"] is True

    def test_extracts_dates(self, sample_university_config):
        text = (
            "M.Sc. Computer Science.\n"
            "Application deadline: 2025-01-15\n"
            "Applications open from: 2024-11-01\n"
            "Decision date: 2025-03-01"
        )
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["dates"]["application_deadline"] == "2025-01-15"
        assert result["dates"]["application_open_date"] == "2024-11-01"
        assert result["dates"]["decision_date"] == "2025-03-01"

    def test_extracts_tuition_fee_with_currency(self, sample_university_config):
        text = "M.Sc. Computer Science. Tuition fee: €300 per semester."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["finance"]["tuition_fee"] is not None
        assert result["finance"]["tuition_fee"]["amount"] == 300.0
        assert result["finance"]["tuition_fee"]["currency"] == "EUR"

    def test_extracts_application_fee(self, sample_university_config):
        text = "M.Sc. Computer Science. Application fee: $75 required."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["finance"]["application_fee"] is not None
        assert result["finance"]["application_fee"]["amount"] == 75.0
        assert result["finance"]["application_fee"]["currency"] == "USD"

    def test_extracts_fee_with_comma(self, sample_university_config):
        text = "M.Sc. Computer Science. Tuition fees: £9,250 per year."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["finance"]["tuition_fee"] is not None
        assert result["finance"]["tuition_fee"]["amount"] == 9250.0
        assert result["finance"]["tuition_fee"]["currency"] == "GBP"

    def test_extracts_admission_status_open(self, sample_university_config):
        text = "M.Sc. Computer Science. Applications are open for Winter 2025."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["admission_status"] == "OPEN"

    def test_extracts_admission_status_closed(self, sample_university_config):
        text = "M.Sc. Computer Science. Admissions closed for this intake."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["admission_status"] == "CLOSED"

    def test_defaults_to_upcoming_status(self, sample_university_config):
        text = "M.Sc. Computer Science at TUM."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["admission_status"] == "UPCOMING"

    def test_extracts_intake(self, sample_university_config):
        text = "M.Sc. Computer Science. Intake: Winter 2025."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["intake"] == "Winter 2025"

    def test_extracts_department(self, sample_university_config):
        text = "M.Sc. Computer Science. Department of Informatics at TUM."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["department"] == "Informatics"

    def test_includes_university_fields(self, sample_university_config):
        text = "M.Sc. Computer Science at TUM."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["university_name"] == "Technical University of Munich"
        assert result["university_short_name"] == "TUM"
        assert result["country"] == "Germany"
        assert result["city"] == "Munich"
        assert result["website"] == "https://www.tum.de"

    def test_extracts_links(self, sample_university_config):
        text = (
            "M.Sc. Computer Science.\n"
            "Apply at https://campus.tum.de/apply\n"
            "Program details: https://www.tum.de/programs/cs"
        )
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["links"]["apply_link"] == "https://campus.tum.de/apply"
        assert result["links"]["program_page"] == "https://www.tum.de/programs/cs"
        assert (
            result["links"]["admission_page"]
            == "https://www.tum.de/en/studies/application"
        )

    def test_full_extraction(self, sample_university_config):
        """Test extraction from a realistic page text."""
        text = (
            "M.Sc. Computer Science\n"
            "Department of Informatics\n"
            "Technical University of Munich\n\n"
            "Applications are open for Winter 2025.\n"
            "Application deadline: 2025-01-15\n"
            "Applications open from: 2024-11-01\n\n"
            "Requirements:\n"
            "- IELTS: 6.5 or TOEFL iBT: 88\n"
            "- Minimum GPA of 3.0/4.0\n"
            "- 2 letters of recommendation\n"
            "- Statement of purpose is required\n"
            "- No GRE required\n\n"
            "Tuition fee: €300 per semester\n"
            "Application fee: €50\n\n"
            "Apply at https://campus.tum.de/apply\n"
            "Program page: https://www.tum.de/programs/cs\n"
        )
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert "Computer Science" in result["program_name"]
        assert result["degree_type"] == "Masters"
        assert result["department"] == "Informatics"
        assert result["admission_status"] == "OPEN"
        assert result["intake"] == "Winter 2025"
        assert result["dates"]["application_deadline"] == "2025-01-15"
        assert result["dates"]["application_open_date"] == "2024-11-01"
        assert result["requirements"]["ielts_score"] == 6.5
        assert result["requirements"]["toefl_score"] == 88
        assert result["requirements"]["minimum_gpa"] == 3.0
        assert result["requirements"]["lor_count"] == 2
        assert result["requirements"]["sop_required"] is True
        assert result["requirements"]["gre_required"] is False
        assert result["finance"]["tuition_fee"]["amount"] == 300.0
        assert result["finance"]["tuition_fee"]["currency"] == "EUR"

    def test_program_label_fallback(self, sample_university_config):
        """Test fallback extraction using Program: label."""
        text = "Program: Advanced Data Analytics\nSome other info."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["program_name"] == "Advanced Data Analytics"

    def test_work_experience_required(self, sample_university_config):
        text = "M.Sc. Computer Science. Requires 2 years of work experience."
        result = extract_with_regex(text, sample_university_config)
        assert result is not None
        assert result["requirements"]["work_experience_required"] is True
