"""Field validator for extracted program records.

Validates extracted fields (dates, scores, fees, admission_status) and sets
invalid values to None rather than raising exceptions. All validation errors
are logged and returned as structured ValidationError objects.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Date format: YYYY-MM-DD
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Valid ranges for scores
_IELTS_RANGE = (0.0, 9.0)
_TOEFL_RANGE = (0, 120)
_GPA_RANGE = (0.0, 4.0)

# Valid admission statuses
_VALID_ADMISSION_STATUSES = {"OPEN", "CLOSED", "UPCOMING", "EXTENDED"}

# Date fields to validate
_DATE_FIELDS = [
    ("dates", "application_open_date"),
    ("dates", "application_deadline"),
    ("dates", "decision_date"),
]

# Score fields with their valid ranges
_SCORE_FIELDS = [
    ("requirements", "ielts_score", _IELTS_RANGE),
    ("requirements", "toefl_score", _TOEFL_RANGE),
    ("requirements", "minimum_gpa", _GPA_RANGE),
]

# Fee fields that must be non-negative
_FEE_FIELDS = [
    ("finance", "application_fee", "amount"),
    ("finance", "tuition_fee", "amount"),
]


@dataclass
class ValidationError:
    """Represents a single field validation error."""

    field_name: str  # e.g., "requirements.ielts_score"
    invalid_value: Any  # The original invalid value
    expected_range: str  # e.g., "[0, 9]"
    message: str  # Human-readable error message


@dataclass
class ValidationResult:
    """Result of validating a program record."""

    record: dict  # The validated record (invalid fields set to null)
    errors: list = field(default_factory=list)  # List of ValidationError objects


def _validate_date(value: Any) -> Optional[str]:
    """Validate a date string matches YYYY-MM-DD format and is a real calendar date.

    Args:
        value: The value to validate.

    Returns:
        The date string if valid, None otherwise.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        return None
    if not _DATE_PATTERN.match(value):
        return None
    # Verify it represents a real calendar date
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None
    return value


def _validate_score(value: Any, min_val: float, max_val: float) -> Optional[float]:
    """Validate a numeric score falls within the expected range.

    Args:
        value: The value to validate.
        min_val: Minimum acceptable value (inclusive).
        max_val: Maximum acceptable value (inclusive).

    Returns:
        The numeric value if valid, None otherwise.
    """
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if min_val <= num <= max_val:
        return num
    return None


def _validate_fee(value: Any) -> Optional[float]:
    """Validate a fee amount is non-negative.

    Args:
        value: The value to validate.

    Returns:
        The fee amount if valid (non-negative), None otherwise.
    """
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num >= 0:
        return num
    return None


def _validate_admission_status(value: Any) -> Optional[str]:
    """Validate admission_status is one of the allowed values.

    Args:
        value: The value to validate.

    Returns:
        The status string if valid, None otherwise.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        return None
    if value in _VALID_ADMISSION_STATUSES:
        return value
    return None


def validate_program_record(raw: dict) -> ValidationResult:
    """Validate extracted program record fields and nullify invalid values.

    Takes a raw dict (from regex or LLM extraction) and returns a ValidationResult
    containing the validated dict and a list of validation errors. Invalid fields
    are set to None and a warning is logged. This function never raises exceptions.

    Args:
        raw: Raw extracted program record as a dictionary.

    Returns:
        A ValidationResult with the validated record and list of ValidationError objects.
    """
    result = _deep_copy_dict(raw)
    errors: list[ValidationError] = []

    # Validate date fields
    for section, field_name in _DATE_FIELDS:
        section_dict = result.get(section)
        if not isinstance(section_dict, dict):
            continue
        if field_name in section_dict:
            original = section_dict[field_name]
            validated = _validate_date(original)
            if original is not None and validated is None:
                full_field_name = f"{section}.{field_name}"
                error = ValidationError(
                    field_name=full_field_name,
                    invalid_value=original,
                    expected_range="YYYY-MM-DD (valid calendar date)",
                    message=f"Invalid date value for {full_field_name}: {original!r} (expected YYYY-MM-DD format representing a real calendar date)",
                )
                errors.append(error)
                logger.warning(
                    "Invalid date value for %s.%s: %r (expected YYYY-MM-DD format)",
                    section,
                    field_name,
                    original,
                )
            section_dict[field_name] = validated

    # Validate score fields
    for section, field_name, (min_val, max_val) in _SCORE_FIELDS:
        section_dict = result.get(section)
        if not isinstance(section_dict, dict):
            continue
        if field_name in section_dict:
            original = section_dict[field_name]
            validated = _validate_score(original, min_val, max_val)
            if original is not None and validated is None:
                full_field_name = f"{section}.{field_name}"
                error = ValidationError(
                    field_name=full_field_name,
                    invalid_value=original,
                    expected_range=f"[{min_val}, {max_val}]",
                    message=f"Invalid score value for {full_field_name}: {original!r} (expected range [{min_val}, {max_val}])",
                )
                errors.append(error)
                logger.warning(
                    "Invalid score value for %s.%s: %r (expected range [%s, %s])",
                    section,
                    field_name,
                    original,
                    min_val,
                    max_val,
                )
            section_dict[field_name] = validated

    # Validate fee fields
    for section, subsection, field_name in _FEE_FIELDS:
        section_dict = result.get(section)
        if not isinstance(section_dict, dict):
            continue
        sub_dict = section_dict.get(subsection)
        if not isinstance(sub_dict, dict):
            continue
        if field_name in sub_dict:
            original = sub_dict[field_name]
            validated = _validate_fee(original)
            if original is not None and validated is None:
                full_field_name = f"{section}.{subsection}.{field_name}"
                error = ValidationError(
                    field_name=full_field_name,
                    invalid_value=original,
                    expected_range="[0, +∞)",
                    message=f"Invalid fee value for {full_field_name}: {original!r} (expected non-negative number)",
                )
                errors.append(error)
                logger.warning(
                    "Invalid fee value for %s.%s.%s: %r (expected non-negative number)",
                    section,
                    subsection,
                    field_name,
                    original,
                )
            sub_dict[field_name] = validated

    # Validate admission_status
    if "admission_status" in result:
        original = result["admission_status"]
        validated = _validate_admission_status(original)
        if original is not None and validated is None:
            error = ValidationError(
                field_name="admission_status",
                invalid_value=original,
                expected_range="OPEN, CLOSED, UPCOMING, EXTENDED",
                message=f"Invalid admission_status: {original!r} (expected one of: OPEN, CLOSED, UPCOMING, EXTENDED)",
            )
            errors.append(error)
            logger.warning(
                "Invalid admission_status: %r (expected one of: OPEN, CLOSED, UPCOMING, EXTENDED)",
                original,
            )
        result["admission_status"] = validated

    return ValidationResult(record=result, errors=errors)


def _deep_copy_dict(d: Any) -> Any:
    """Create a deep copy of nested dicts/lists without importing copy module.

    Args:
        d: The value to deep copy.

    Returns:
        A deep copy of the input.
    """
    if isinstance(d, dict):
        return {k: _deep_copy_dict(v) for k, v in d.items()}
    if isinstance(d, list):
        return [_deep_copy_dict(item) for item in d]
    return d
