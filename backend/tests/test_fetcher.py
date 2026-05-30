"""Tests for the Playwright page fetcher module."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.scraper.fetcher import fetch_page, FetchError


@pytest.mark.asyncio
async def test_fetch_page_returns_html():
    """fetch_page returns rendered HTML on successful navigation."""
    mock_page = AsyncMock()
    mock_page.goto = AsyncMock()
    mock_page.content = AsyncMock(return_value="<html><body>Hello</body></html>")

    mock_context = AsyncMock()
    mock_context.new_page = AsyncMock(return_value=mock_page)

    mock_browser = AsyncMock()
    mock_browser.new_context = AsyncMock(return_value=mock_context)
    mock_browser.close = AsyncMock()

    mock_chromium = AsyncMock()
    mock_chromium.launch = AsyncMock(return_value=mock_browser)

    mock_playwright = AsyncMock()
    mock_playwright.chromium = mock_chromium

    mock_async_playwright = MagicMock()
    mock_async_playwright.__aenter__ = AsyncMock(return_value=mock_playwright)
    mock_async_playwright.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "backend.scraper.fetcher.async_playwright", return_value=mock_async_playwright
    ):
        result = await fetch_page("https://example.com")

    assert result == "<html><body>Hello</body></html>"
    mock_page.goto.assert_called_once_with(
        "https://example.com", wait_until="networkidle", timeout=30000
    )


@pytest.mark.asyncio
async def test_fetch_page_raises_fetch_error_on_timeout():
    """fetch_page raises FetchError with descriptive message on timeout."""
    from playwright.async_api import TimeoutError as PlaywrightTimeout

    mock_page = AsyncMock()
    mock_page.goto = AsyncMock(side_effect=PlaywrightTimeout("Timeout 30000ms exceeded"))

    mock_context = AsyncMock()
    mock_context.new_page = AsyncMock(return_value=mock_page)

    mock_browser = AsyncMock()
    mock_browser.new_context = AsyncMock(return_value=mock_context)
    mock_browser.close = AsyncMock()

    mock_chromium = AsyncMock()
    mock_chromium.launch = AsyncMock(return_value=mock_browser)

    mock_playwright = AsyncMock()
    mock_playwright.chromium = mock_chromium

    mock_async_playwright = MagicMock()
    mock_async_playwright.__aenter__ = AsyncMock(return_value=mock_playwright)
    mock_async_playwright.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "backend.scraper.fetcher.async_playwright", return_value=mock_async_playwright
    ):
        with pytest.raises(FetchError) as exc_info:
            await fetch_page("https://slow-site.example.com")

    assert "Timeout" in str(exc_info.value)
    assert "slow-site.example.com" in str(exc_info.value)


@pytest.mark.asyncio
async def test_fetch_page_raises_fetch_error_on_network_error():
    """fetch_page raises FetchError with descriptive message on network failure."""
    mock_page = AsyncMock()
    mock_page.goto = AsyncMock(side_effect=Exception("net::ERR_NAME_NOT_RESOLVED"))

    mock_context = AsyncMock()
    mock_context.new_page = AsyncMock(return_value=mock_page)

    mock_browser = AsyncMock()
    mock_browser.new_context = AsyncMock(return_value=mock_context)
    mock_browser.close = AsyncMock()

    mock_chromium = AsyncMock()
    mock_chromium.launch = AsyncMock(return_value=mock_browser)

    mock_playwright = AsyncMock()
    mock_playwright.chromium = mock_chromium

    mock_async_playwright = MagicMock()
    mock_async_playwright.__aenter__ = AsyncMock(return_value=mock_playwright)
    mock_async_playwright.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "backend.scraper.fetcher.async_playwright", return_value=mock_async_playwright
    ):
        with pytest.raises(FetchError) as exc_info:
            await fetch_page("https://nonexistent.example.com")

    assert "Failed to fetch" in str(exc_info.value)
    assert "nonexistent.example.com" in str(exc_info.value)


@pytest.mark.asyncio
async def test_fetch_page_closes_browser_on_success():
    """Browser is closed after successful page fetch."""
    mock_page = AsyncMock()
    mock_page.goto = AsyncMock()
    mock_page.content = AsyncMock(return_value="<html></html>")

    mock_context = AsyncMock()
    mock_context.new_page = AsyncMock(return_value=mock_page)

    mock_browser = AsyncMock()
    mock_browser.new_context = AsyncMock(return_value=mock_context)
    mock_browser.close = AsyncMock()

    mock_chromium = AsyncMock()
    mock_chromium.launch = AsyncMock(return_value=mock_browser)

    mock_playwright = AsyncMock()
    mock_playwright.chromium = mock_chromium

    mock_async_playwright = MagicMock()
    mock_async_playwright.__aenter__ = AsyncMock(return_value=mock_playwright)
    mock_async_playwright.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "backend.scraper.fetcher.async_playwright", return_value=mock_async_playwright
    ):
        await fetch_page("https://example.com")

    mock_browser.close.assert_called_once()


def test_fetch_error_is_exception():
    """FetchError is a proper Exception subclass with a message."""
    error = FetchError("something went wrong")
    assert isinstance(error, Exception)
    assert str(error) == "something went wrong"
