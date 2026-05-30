"""HTML parser module using BeautifulSoup to extract visible text content."""

import re

from bs4 import BeautifulSoup


def parse_html(html: str) -> str:
    """Extract visible text content from HTML, stripping all tags.

    Removes script and style elements before extracting text to ensure
    only human-readable content is returned.

    Args:
        html: Raw HTML string to parse.

    Returns:
        Extracted visible text content with whitespace normalized.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Remove script and style elements entirely
    for element in soup(["script", "style"]):
        element.decompose()

    # Extract text, using a separator to avoid words merging across tags
    text = soup.get_text(separator=" ")

    # Normalize whitespace: collapse multiple whitespace chars into single space
    text = re.sub(r"\s+", " ", text).strip()

    return text
