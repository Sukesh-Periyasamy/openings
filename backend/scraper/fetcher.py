"""Playwright-based page fetcher for scraping rendered HTML.

Uses Playwright async API to launch a headless browser, navigate to a URL,
wait for the page to fully load, and return the rendered HTML content.
"""

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout


class FetchError(Exception):
    """Raised when a page fetch fails due to timeout, network error, or browser issue."""

    pass


async def fetch_page(url: str) -> str:
    """Fetch rendered HTML from a URL using a headless browser.

    Launches a Chromium browser, navigates to the given URL, waits for the
    network to become idle, and returns the fully rendered HTML content.

    Args:
        url: The URL to fetch.

    Returns:
        The rendered HTML content of the page as a string.

    Raises:
        FetchError: If the page cannot be fetched due to timeout, network error,
            or any other browser-related failure.
    """
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                context = await browser.new_context()
                page = await context.new_page()
                await page.goto(url, wait_until="networkidle", timeout=30000)
                html = await page.content()
                return html
            finally:
                await browser.close()
    except PlaywrightTimeout:
        raise FetchError(
            f"Timeout while fetching '{url}': page did not load within 30 seconds"
        )
    except Exception as e:
        raise FetchError(f"Failed to fetch '{url}': {e}")
