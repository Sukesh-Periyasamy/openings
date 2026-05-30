"""Accuracy validation tooling for extraction pipeline.

Compares extracted program records against manually verified ground truth
to measure per-field and overall extraction accuracy. Generates structured
accuracy reports with below-target flagging.

Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6
"""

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
        fields: List of field names to compare.

    Returns:
        Dict with keys: matches (list), mismatches (list of {field, expected, actual}),
        field_accuracy (dict of field -> bool), overall_match_ratio (float).
    """
    matches: list[str] = []
    mismatches: list[dict[str, Any]] = []
    field_accuracy: dict[str, bool] = {}

    for field in fields:
        expected = ground_truth.get(field)
        actual = extracted.get(field)

        if _values_match(actual, expected):
            matches.append(field)
            field_accuracy[field] = True
        else:
            mismatches.append({
                "field": field,
                "expected": expected,
                "actual": actual,
            })
            field_accuracy[field] = False

    total = len(fields)
    overall_match_ratio = len(matches) / total if total > 0 else 0.0

    return {
        "matches": matches,
        "mismatches": mismatches,
        "field_accuracy": field_accuracy,
        "overall_match_ratio": overall_match_ratio,
    }


def generate_accuracy_report(
    comparisons: list[dict],
    target_accuracy: float = 0.9,
) -> dict:
    """Generate an accuracy report from a list of record comparisons.

    Args:
        comparisons: List of compare_records() results, each optionally
            including a "url" key for traceability.
        target_accuracy: The accuracy threshold (default 0.9).

    Returns:
        Dict with: per_field_accuracy (dict), overall_accuracy (float),
        below_target (bool), target_accuracy (float),
        lowest_accuracy_fields (list sorted ascending by accuracy),
        total_records (int), total_fields_checked (int),
        total_correct (int), incorrect_extractions (list of {field, expected, actual, url}).
    """
    # Collect per-field counts
    field_correct: dict[str, int] = {}
    field_total: dict[str, int] = {}
    incorrect_extractions: list[dict[str, Any]] = []
    total_correct = 0
    total_fields_checked = 0

    for comparison in comparisons:
        url = comparison.get("url", "")
        field_accuracy = comparison.get("field_accuracy", {})
        mismatches = comparison.get("mismatches", [])

        for field, is_correct in field_accuracy.items():
            field_total[field] = field_total.get(field, 0) + 1
            total_fields_checked += 1
            if is_correct:
                field_correct[field] = field_correct.get(field, 0) + 1
                total_correct += 1

        for mismatch in mismatches:
            incorrect_extractions.append({
                "url": url,
                "field": mismatch["field"],
                "expected": mismatch["expected"],
                "actual": mismatch["actual"],
            })

    # Compute per-field accuracy ratios
    per_field_accuracy: dict[str, float] = {}
    for field in field_total:
        correct = field_correct.get(field, 0)
        total = field_total[field]
        per_field_accuracy[field] = correct / total if total > 0 else 0.0

    # Compute overall accuracy
    overall_accuracy = (
        total_correct / total_fields_checked if total_fields_checked > 0 else 0.0
    )

    # Determine below-target status
    below_target = overall_accuracy < target_accuracy

    # Find fields with lowest accuracy, sorted ascending
    lowest_accuracy_fields = sorted(
        [f for f, acc in per_field_accuracy.items() if acc < target_accuracy],
        key=lambda f: per_field_accuracy[f],
    )

    return {
        "per_field_accuracy": per_field_accuracy,
        "overall_accuracy": overall_accuracy,
        "below_target": below_target,
        "target_accuracy": target_accuracy,
        "lowest_accuracy_fields": lowest_accuracy_fields,
        "total_records": len(comparisons),
        "total_fields_checked": total_fields_checked,
        "total_correct": total_correct,
        "incorrect_extractions": incorrect_extractions,
    }


def _values_match(actual: Any, expected: Any) -> bool:
    """Compare two values for equality with type-aware handling.

    Handles numeric comparisons (int vs float) and case-insensitive
    string comparisons.
    """
    if actual is None and expected is None:
        return True
    if actual is None or expected is None:
        return False

    # Numeric comparison (handles int vs float, e.g., 6 == 6.0)
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return float(actual) == float(expected)

    # Case-insensitive string comparison
    if isinstance(actual, str) and isinstance(expected, str):
        return actual.strip().lower() == expected.strip().lower()

    # Boolean comparison
    if isinstance(actual, bool) and isinstance(expected, bool):
        return actual == expected

    # Default equality
    return actual == expected
