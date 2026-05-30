"""Content hash computation for change detection.

Computes SHA-256 hex digests of page text content to enable
efficient change detection without re-extracting unchanged pages.
"""

import hashlib


def compute_hash(text: str) -> str:
    """Compute SHA-256 hex digest of the given text content.

    Args:
        text: The text content to hash (typically extracted page body text).

    Returns:
        A lowercase hexadecimal string representing the SHA-256 digest.
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
