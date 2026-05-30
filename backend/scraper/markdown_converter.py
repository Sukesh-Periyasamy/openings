"""Markdown converter module for converting raw HTML to clean markdown text."""

from bs4 import BeautifulSoup
from markdownify import markdownify as md


# Elements to remove before conversion (navigation, boilerplate)
_BOILERPLATE_TAGS = ["nav", "footer", "aside", "header"]


def convert_to_markdown(html: str) -> str:
    """Convert raw HTML to clean markdown text.

    Removes navigation, footers, sidebars, and boilerplate.
    Preserves headings, lists, tables, and links.

    Args:
        html: Raw HTML string from Playwright fetch.

    Returns:
        Clean markdown string suitable for LLM extraction.
    """
    if not html or not html.strip():
        return ""

    soup = BeautifulSoup(html, "html.parser")

    # Remove boilerplate elements
    for tag_name in _BOILERPLATE_TAGS:
        for element in soup.find_all(tag_name):
            element.decompose()

    # Check if there's any meaningful content left after removing boilerplate
    remaining_text = soup.get_text(strip=True)
    if not remaining_text:
        return ""

    # Convert cleaned HTML to markdown
    # markdownify preserves headings, lists, tables, and links by default
    markdown = md(
        str(soup),
        heading_style="ATX",
        bullets="-",
        strip=["script", "style", "img"],
    )

    # Clean up excessive whitespace while preserving structure
    lines = markdown.splitlines()
    cleaned_lines = []
    prev_blank = False
    for line in lines:
        stripped = line.rstrip()
        if not stripped:
            if not prev_blank:
                cleaned_lines.append("")
                prev_blank = True
        else:
            cleaned_lines.append(stripped)
            prev_blank = False

    # Remove leading/trailing blank lines
    result = "\n".join(cleaned_lines).strip()
    return result
