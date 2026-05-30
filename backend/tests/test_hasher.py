"""Unit tests for backend.scraper.hasher module."""

import hashlib

from backend.scraper.hasher import compute_hash


def test_compute_hash_returns_sha256_hex_digest():
    """compute_hash should return the SHA-256 hex digest of the input text."""
    text = "Hello, World!"
    expected = hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert compute_hash(text) == expected


def test_compute_hash_deterministic():
    """Same input should always produce the same hash."""
    text = "admission deadline 2025-01-15"
    assert compute_hash(text) == compute_hash(text)


def test_compute_hash_different_inputs_produce_different_hashes():
    """Different inputs should produce different hashes."""
    hash1 = compute_hash("page content version 1")
    hash2 = compute_hash("page content version 2")
    assert hash1 != hash2


def test_compute_hash_empty_string():
    """Empty string should produce a valid SHA-256 hash."""
    result = compute_hash("")
    expected = hashlib.sha256(b"").hexdigest()
    assert result == expected
    assert len(result) == 64  # SHA-256 hex digest is 64 chars


def test_compute_hash_unicode_content():
    """Unicode content should be handled correctly via UTF-8 encoding."""
    text = "Technische Universität München — Bewerbung"
    expected = hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert compute_hash(text) == expected
