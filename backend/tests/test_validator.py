"""Unit tests for the field validator module."""

import logging

import pytest
from backend.scraper.validator import (
    ValidationError,
    ValidationResult,
    validate_program_record,
)


class TestValidateDates:
    """Tests for date field validation."""

    def test_valid_date_passes(self):
        raw = {"dates": {"application_deadline": "2025-01-15"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] == "2025-01-15"
        assert result.errors == []

    def test_invalid_date_format_set_to_none(self):
        raw = {"dates": {"application_deadline": "15/01/2025"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] is None
        assert len(result.errors) == 1
        assert result.errors[0].field_name == "dates.application_deadline"
        assert result.errors[0].invalid_value == "15/01/2025"

    def test_invalid_date_partial_format(self):
        raw = {"dates": {"application_open_date": "2025-1-5"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_open_date"] is None

    def test_invalid_date_text(self):
        raw = {"dates": {"decision_date": "January 15, 2025"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["decision_date"] is None

    def test_none_date_stays_none(self):
        raw = {"dates": {"application_deadline": None}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] is None
        assert result.errors == []

    def test_all_date_fields_validated(self):
        raw = {
            "dates": {
                "application_open_date": "2024-11-01",
                "application_deadline": "bad-date",
                "decision_date": "2025-03-01",
            }
        }
        result = validate_program_record(raw)
        assert result.record["dates"]["application_open_date"] == "2024-11-01"
        assert result.record["dates"]["application_deadline"] is None
        assert result.record["dates"]["decision_date"] == "2025-03-01"

    def test_impossible_date_rejected(self):
        """Feb 30 is not a real calendar date."""
        raw = {"dates": {"application_deadline": "2025-02-30"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] is None
        assert len(result.errors) == 1
        assert result.errors[0].field_name == "dates.application_deadline"

    def test_impossible_date_feb_29_non_leap_year(self):
        """Feb 29 in a non-leap year is invalid."""
        raw = {"dates": {"application_deadline": "2025-02-29"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] is None

    def test_valid_leap_year_date(self):
        """Feb 29 in a leap year is valid."""
        raw = {"dates": {"application_deadline": "2024-02-29"}}
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] == "2024-02-29"


class TestValidateScores:
    """Tests for score field validation."""

    def test_valid_ielts_score(self):
        raw = {"requirements": {"ielts_score": 6.5}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] == 6.5

    def test_ielts_score_zero_valid(self):
        raw = {"requirements": {"ielts_score": 0}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] == 0.0

    def test_ielts_score_nine_valid(self):
        raw = {"requirements": {"ielts_score": 9.0}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] == 9.0

    def test_ielts_score_too_high(self):
        raw = {"requirements": {"ielts_score": 9.5}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] is None
        assert len(result.errors) == 1
        assert result.errors[0].field_name == "requirements.ielts_score"
        assert result.errors[0].expected_range == "[0.0, 9.0]"

    def test_ielts_score_negative(self):
        raw = {"requirements": {"ielts_score": -1}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] is None

    def test_valid_toefl_score(self):
        raw = {"requirements": {"toefl_score": 88}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["toefl_score"] == 88.0

    def test_toefl_score_zero_valid(self):
        raw = {"requirements": {"toefl_score": 0}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["toefl_score"] == 0.0

    def test_toefl_score_120_valid(self):
        raw = {"requirements": {"toefl_score": 120}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["toefl_score"] == 120.0

    def test_toefl_score_too_high(self):
        raw = {"requirements": {"toefl_score": 121}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["toefl_score"] is None

    def test_toefl_score_negative(self):
        raw = {"requirements": {"toefl_score": -5}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["toefl_score"] is None

    def test_valid_gpa(self):
        raw = {"requirements": {"minimum_gpa": 3.0}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["minimum_gpa"] == 3.0

    def test_gpa_zero_valid(self):
        raw = {"requirements": {"minimum_gpa": 0.0}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["minimum_gpa"] == 0.0

    def test_gpa_four_valid(self):
        raw = {"requirements": {"minimum_gpa": 4.0}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["minimum_gpa"] == 4.0

    def test_gpa_too_high(self):
        raw = {"requirements": {"minimum_gpa": 4.1}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["minimum_gpa"] is None

    def test_gpa_negative(self):
        raw = {"requirements": {"minimum_gpa": -0.5}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["minimum_gpa"] is None

    def test_score_as_string_valid(self):
        raw = {"requirements": {"ielts_score": "7.0"}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] == 7.0

    def test_score_as_invalid_string(self):
        raw = {"requirements": {"ielts_score": "high"}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["ielts_score"] is None

    def test_none_score_stays_none(self):
        raw = {"requirements": {"toefl_score": None}}
        result = validate_program_record(raw)
        assert result.record["requirements"]["toefl_score"] is None
        assert result.errors == []


class TestValidateFees:
    """Tests for fee field validation."""

    def test_valid_fee(self):
        raw = {"finance": {"application_fee": {"amount": 50.0, "currency": "EUR"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["application_fee"]["amount"] == 50.0

    def test_zero_fee_valid(self):
        raw = {"finance": {"tuition_fee": {"amount": 0, "currency": "EUR"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["tuition_fee"]["amount"] == 0.0

    def test_negative_fee_set_to_none(self):
        raw = {"finance": {"application_fee": {"amount": -10, "currency": "USD"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["application_fee"]["amount"] is None
        assert len(result.errors) == 1
        assert result.errors[0].field_name == "finance.application_fee.amount"

    def test_fee_as_string_valid(self):
        raw = {"finance": {"tuition_fee": {"amount": "300", "currency": "EUR"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["tuition_fee"]["amount"] == 300.0

    def test_fee_as_invalid_string(self):
        raw = {"finance": {"tuition_fee": {"amount": "free", "currency": "EUR"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["tuition_fee"]["amount"] is None

    def test_none_fee_stays_none(self):
        raw = {"finance": {"application_fee": {"amount": None, "currency": "EUR"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["application_fee"]["amount"] is None
        assert result.errors == []

    def test_currency_preserved(self):
        raw = {"finance": {"application_fee": {"amount": 25, "currency": "GBP"}}}
        result = validate_program_record(raw)
        assert result.record["finance"]["application_fee"]["currency"] == "GBP"


class TestValidateAdmissionStatus:
    """Tests for admission_status field validation."""

    def test_valid_open(self):
        raw = {"admission_status": "OPEN"}
        result = validate_program_record(raw)
        assert result.record["admission_status"] == "OPEN"
        assert result.errors == []

    def test_valid_closed(self):
        raw = {"admission_status": "CLOSED"}
        result = validate_program_record(raw)
        assert result.record["admission_status"] == "CLOSED"

    def test_valid_upcoming(self):
        raw = {"admission_status": "UPCOMING"}
        result = validate_program_record(raw)
        assert result.record["admission_status"] == "UPCOMING"

    def test_valid_extended(self):
        raw = {"admission_status": "EXTENDED"}
        result = validate_program_record(raw)
        assert result.record["admission_status"] == "EXTENDED"

    def test_invalid_status_set_to_none(self):
        raw = {"admission_status": "PENDING"}
        result = validate_program_record(raw)
        assert result.record["admission_status"] is None
        assert len(result.errors) == 1
        assert result.errors[0].field_name == "admission_status"
        assert result.errors[0].invalid_value == "PENDING"
        assert "OPEN" in result.errors[0].expected_range

    def test_lowercase_status_invalid(self):
        raw = {"admission_status": "open"}
        result = validate_program_record(raw)
        assert result.record["admission_status"] is None

    def test_none_status_stays_none(self):
        raw = {"admission_status": None}
        result = validate_program_record(raw)
        assert result.record["admission_status"] is None
        assert result.errors == []

    def test_non_string_status_invalid(self):
        raw = {"admission_status": 123}
        result = validate_program_record(raw)
        assert result.record["admission_status"] is None
        assert len(result.errors) == 1


class TestValidateFullRecord:
    """Tests for full record validation with mixed valid/invalid fields."""

    def test_full_valid_record(self):
        raw = {
            "university_name": "TUM",
            "program_name": "M.Sc. Computer Science",
            "admission_status": "OPEN",
            "dates": {
                "application_open_date": "2024-11-01",
                "application_deadline": "2025-01-15",
                "decision_date": "2025-03-01",
            },
            "requirements": {
                "ielts_score": 6.5,
                "toefl_score": 88,
                "minimum_gpa": 3.0,
            },
            "finance": {
                "application_fee": {"amount": 0, "currency": "EUR"},
                "tuition_fee": {"amount": 300, "currency": "EUR"},
            },
        }
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] == "2025-01-15"
        assert result.record["requirements"]["ielts_score"] == 6.5
        assert result.record["finance"]["tuition_fee"]["amount"] == 300.0
        assert result.record["admission_status"] == "OPEN"
        assert result.errors == []

    def test_mixed_valid_invalid_fields(self):
        raw = {
            "admission_status": "INVALID",
            "dates": {
                "application_deadline": "2025-01-15",
                "decision_date": "March 2025",
            },
            "requirements": {
                "ielts_score": 10.0,
                "toefl_score": 88,
                "minimum_gpa": 3.0,
            },
            "finance": {
                "application_fee": {"amount": -5, "currency": "EUR"},
                "tuition_fee": {"amount": 300, "currency": "EUR"},
            },
        }
        result = validate_program_record(raw)
        assert result.record["dates"]["application_deadline"] == "2025-01-15"
        assert result.record["dates"]["decision_date"] is None
        assert result.record["requirements"]["ielts_score"] is None
        assert result.record["requirements"]["toefl_score"] == 88.0
        assert result.record["requirements"]["minimum_gpa"] == 3.0
        assert result.record["finance"]["application_fee"]["amount"] is None
        assert result.record["finance"]["tuition_fee"]["amount"] == 300.0
        assert result.record["admission_status"] is None
        # Should have 4 errors: decision_date, ielts_score, application_fee, admission_status
        assert len(result.errors) == 4

    def test_missing_sections_handled_gracefully(self):
        raw = {"university_name": "TUM", "program_name": "CS"}
        result = validate_program_record(raw)
        assert result.record["university_name"] == "TUM"
        assert result.record["program_name"] == "CS"
        assert result.errors == []

    def test_empty_dict(self):
        result = validate_program_record({})
        assert result.record == {}
        assert result.errors == []

    def test_non_dict_section_skipped(self):
        raw = {"dates": "not a dict", "requirements": None}
        result = validate_program_record(raw)
        assert result.record["dates"] == "not a dict"
        assert result.record["requirements"] is None

    def test_does_not_mutate_input(self):
        raw = {"dates": {"application_deadline": "bad-date"}}
        validate_program_record(raw)
        assert raw["dates"]["application_deadline"] == "bad-date"

    def test_validation_result_type(self):
        raw = {"dates": {"application_deadline": "2025-01-15"}}
        result = validate_program_record(raw)
        assert isinstance(result, ValidationResult)
        assert isinstance(result.record, dict)
        assert isinstance(result.errors, list)


class TestValidationErrorStructure:
    """Tests for ValidationError object structure."""

    def test_error_has_all_fields(self):
        raw = {"requirements": {"ielts_score": 15.0}}
        result = validate_program_record(raw)
        assert len(result.errors) == 1
        error = result.errors[0]
        assert isinstance(error, ValidationError)
        assert error.field_name == "requirements.ielts_score"
        assert error.invalid_value == 15.0
        assert error.expected_range == "[0.0, 9.0]"
        assert "ielts_score" in error.message

    def test_multiple_errors_collected(self):
        raw = {
            "dates": {"application_deadline": "bad"},
            "requirements": {"ielts_score": 99, "toefl_score": -1},
            "finance": {"application_fee": {"amount": -10}},
            "admission_status": "MAYBE",
        }
        result = validate_program_record(raw)
        assert len(result.errors) == 5
        field_names = [e.field_name for e in result.errors]
        assert "dates.application_deadline" in field_names
        assert "requirements.ielts_score" in field_names
        assert "requirements.toefl_score" in field_names
        assert "finance.application_fee.amount" in field_names
        assert "admission_status" in field_names


class TestValidationLogging:
    """Tests for validation error logging."""

    def test_invalid_date_logs_warning(self, caplog):
        raw = {"dates": {"application_deadline": "15/01/2025"}}
        with caplog.at_level(logging.WARNING):
            validate_program_record(raw)
        assert "Invalid date value" in caplog.text
        assert "application_deadline" in caplog.text

    def test_invalid_score_logs_warning(self, caplog):
        raw = {"requirements": {"ielts_score": 15.0}}
        with caplog.at_level(logging.WARNING):
            validate_program_record(raw)
        assert "Invalid score value" in caplog.text
        assert "ielts_score" in caplog.text

    def test_invalid_fee_logs_warning(self, caplog):
        raw = {"finance": {"application_fee": {"amount": -10}}}
        with caplog.at_level(logging.WARNING):
            validate_program_record(raw)
        assert "Invalid fee value" in caplog.text
        assert "application_fee" in caplog.text

    def test_invalid_admission_status_logs_warning(self, caplog):
        raw = {"admission_status": "INVALID"}
        with caplog.at_level(logging.WARNING):
            validate_program_record(raw)
        assert "Invalid admission_status" in caplog.text

    def test_none_values_do_not_log(self, caplog):
        raw = {
            "dates": {"application_deadline": None},
            "requirements": {"ielts_score": None},
            "finance": {"application_fee": {"amount": None}},
            "admission_status": None,
        }
        with caplog.at_level(logging.WARNING):
            validate_program_record(raw)
        assert caplog.text == ""
