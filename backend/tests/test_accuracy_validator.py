"""Unit tests for the accuracy validator module.

Tests compare_records and generate_accuracy_report functions for
correctness of accuracy computation, below-target flagging, and
report structure.
"""

import pytest

from backend.scripts.accuracy_validator import compare_records, generate_accuracy_report


class TestCompareRecords:
    """Tests for compare_records function."""

    def test_all_fields_match(self):
        """All matching fields should produce 1.0 match ratio."""
        extracted = {"ielts_score": 6.5, "toefl_score": 88, "gre_required": False}
        ground_truth = {"ielts_score": 6.5, "toefl_score": 88, "gre_required": False}
        fields = ["ielts_score", "toefl_score", "gre_required"]

        result = compare_records(extracted, ground_truth, fields)

        assert result["matches"] == ["ielts_score", "toefl_score", "gre_required"]
        assert result["mismatches"] == []
        assert result["overall_match_ratio"] == 1.0
        assert all(v is True for v in result["field_accuracy"].values())

    def test_all_fields_mismatch(self):
        """All mismatching fields should produce 0.0 match ratio."""
        extracted = {"ielts_score": 7.0, "toefl_score": 100}
        ground_truth = {"ielts_score": 6.5, "toefl_score": 88}
        fields = ["ielts_score", "toefl_score"]

        result = compare_records(extracted, ground_truth, fields)

        assert result["matches"] == []
        assert len(result["mismatches"]) == 2
        assert result["overall_match_ratio"] == 0.0
        assert all(v is False for v in result["field_accuracy"].values())

    def test_partial_match(self):
        """Mix of matches and mismatches should produce correct ratio."""
        extracted = {"ielts_score": 6.5, "toefl_score": 100, "gre_required": False}
        ground_truth = {"ielts_score": 6.5, "toefl_score": 88, "gre_required": False}
        fields = ["ielts_score", "toefl_score", "gre_required"]

        result = compare_records(extracted, ground_truth, fields)

        assert result["matches"] == ["ielts_score", "gre_required"]
        assert len(result["mismatches"]) == 1
        assert result["mismatches"][0]["field"] == "toefl_score"
        assert result["mismatches"][0]["expected"] == 88
        assert result["mismatches"][0]["actual"] == 100
        assert result["overall_match_ratio"] == pytest.approx(2 / 3)

    def test_missing_field_in_extracted(self):
        """Missing field in extracted should count as mismatch."""
        extracted = {"ielts_score": 6.5}
        ground_truth = {"ielts_score": 6.5, "toefl_score": 88}
        fields = ["ielts_score", "toefl_score"]

        result = compare_records(extracted, ground_truth, fields)

        assert "ielts_score" in result["matches"]
        assert result["mismatches"][0]["field"] == "toefl_score"
        assert result["mismatches"][0]["actual"] is None
        assert result["overall_match_ratio"] == 0.5

    def test_numeric_int_float_equivalence(self):
        """Integer and float representations of same value should match."""
        extracted = {"toefl_score": 88}
        ground_truth = {"toefl_score": 88.0}
        fields = ["toefl_score"]

        result = compare_records(extracted, ground_truth, fields)

        assert result["matches"] == ["toefl_score"]
        assert result["overall_match_ratio"] == 1.0

    def test_string_case_insensitive(self):
        """String comparison should be case-insensitive."""
        extracted = {"program_name": "M.Sc. Computer Science"}
        ground_truth = {"program_name": "m.sc. computer science"}
        fields = ["program_name"]

        result = compare_records(extracted, ground_truth, fields)

        assert result["matches"] == ["program_name"]

    def test_empty_fields_list(self):
        """Empty fields list should produce empty results with 0.0 ratio."""
        result = compare_records({"a": 1}, {"a": 1}, [])

        assert result["matches"] == []
        assert result["mismatches"] == []
        assert result["overall_match_ratio"] == 0.0

    def test_both_none_values_match(self):
        """Both None values should be considered a match."""
        extracted = {"gre_required": None}
        ground_truth = {"gre_required": None}
        fields = ["gre_required"]

        result = compare_records(extracted, ground_truth, fields)

        assert result["matches"] == ["gre_required"]


class TestGenerateAccuracyReport:
    """Tests for generate_accuracy_report function."""

    def test_perfect_accuracy(self):
        """All correct comparisons should produce 1.0 accuracy."""
        comparisons = [
            {
                "field_accuracy": {"ielts_score": True, "toefl_score": True},
                "mismatches": [],
                "url": "https://example.com/1",
            },
            {
                "field_accuracy": {"ielts_score": True, "toefl_score": True},
                "mismatches": [],
                "url": "https://example.com/2",
            },
        ]

        report = generate_accuracy_report(comparisons)

        assert report["overall_accuracy"] == 1.0
        assert report["below_target"] is False
        assert report["per_field_accuracy"]["ielts_score"] == 1.0
        assert report["per_field_accuracy"]["toefl_score"] == 1.0
        assert report["lowest_accuracy_fields"] == []
        assert report["total_records"] == 2
        assert report["total_fields_checked"] == 4
        assert report["total_correct"] == 4

    def test_below_target_flagging(self):
        """Accuracy below 90% should flag below_target as True."""
        comparisons = [
            {
                "field_accuracy": {"ielts_score": True, "toefl_score": False},
                "mismatches": [
                    {"field": "toefl_score", "expected": 88, "actual": 100}
                ],
                "url": "https://example.com/1",
            },
        ]

        report = generate_accuracy_report(comparisons, target_accuracy=0.9)

        assert report["overall_accuracy"] == 0.5
        assert report["below_target"] is True
        assert "toefl_score" in report["lowest_accuracy_fields"]

    def test_at_target_not_flagged(self):
        """Accuracy exactly at target should not be flagged."""
        # 9 out of 10 correct = 0.9
        field_accuracy = {f"field_{i}": (i < 9) for i in range(10)}
        mismatches = [{"field": "field_9", "expected": "a", "actual": "b"}]

        comparisons = [
            {
                "field_accuracy": field_accuracy,
                "mismatches": mismatches,
                "url": "https://example.com",
            }
        ]

        report = generate_accuracy_report(comparisons, target_accuracy=0.9)

        assert report["overall_accuracy"] == 0.9
        assert report["below_target"] is False

    def test_lowest_accuracy_fields_sorted_ascending(self):
        """Lowest accuracy fields should be sorted by accuracy ascending."""
        comparisons = [
            {
                "field_accuracy": {
                    "field_a": True,
                    "field_b": False,
                    "field_c": True,
                },
                "mismatches": [{"field": "field_b", "expected": 1, "actual": 2}],
                "url": "url1",
            },
            {
                "field_accuracy": {
                    "field_a": True,
                    "field_b": False,
                    "field_c": False,
                },
                "mismatches": [
                    {"field": "field_b", "expected": 1, "actual": 2},
                    {"field": "field_c", "expected": 3, "actual": 4},
                ],
                "url": "url2",
            },
        ]

        report = generate_accuracy_report(comparisons, target_accuracy=0.9)

        # field_a: 2/2 = 1.0, field_b: 0/2 = 0.0, field_c: 1/2 = 0.5
        assert report["per_field_accuracy"]["field_a"] == 1.0
        assert report["per_field_accuracy"]["field_b"] == 0.0
        assert report["per_field_accuracy"]["field_c"] == 0.5
        # Sorted ascending: field_b (0.0), field_c (0.5)
        assert report["lowest_accuracy_fields"] == ["field_b", "field_c"]

    def test_incorrect_extractions_include_url(self):
        """Incorrect extractions should include url, field, expected, actual."""
        comparisons = [
            {
                "field_accuracy": {"toefl_score": False},
                "mismatches": [
                    {"field": "toefl_score", "expected": 88, "actual": 100}
                ],
                "url": "https://example.com/page1",
            },
        ]

        report = generate_accuracy_report(comparisons)

        assert len(report["incorrect_extractions"]) == 1
        entry = report["incorrect_extractions"][0]
        assert entry["url"] == "https://example.com/page1"
        assert entry["field"] == "toefl_score"
        assert entry["expected"] == 88
        assert entry["actual"] == 100

    def test_empty_comparisons(self):
        """Empty comparisons list should produce zero-value report."""
        report = generate_accuracy_report([])

        assert report["overall_accuracy"] == 0.0
        assert report["below_target"] is True
        assert report["total_records"] == 0
        assert report["total_fields_checked"] == 0
        assert report["total_correct"] == 0
        assert report["incorrect_extractions"] == []
        assert report["lowest_accuracy_fields"] == []

    def test_target_accuracy_included_in_report(self):
        """Report should include the target_accuracy value."""
        report = generate_accuracy_report([], target_accuracy=0.85)

        assert report["target_accuracy"] == 0.85

    def test_comparison_without_url_defaults_empty(self):
        """Comparisons without url key should default to empty string."""
        comparisons = [
            {
                "field_accuracy": {"field_a": False},
                "mismatches": [{"field": "field_a", "expected": 1, "actual": 2}],
            },
        ]

        report = generate_accuracy_report(comparisons)

        assert report["incorrect_extractions"][0]["url"] == ""
