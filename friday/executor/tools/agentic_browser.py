"""
FRIDAY Agentic Browser Module.

Grants FRIDAY the ability to autonomously spin up a headless browser (Playwright),
navigate websites, bypass simple blocks, extract dynamic content, and interact
with the web like a human user.
"""

from __future__ import annotations
import asyncio
from smolagents import tool
from friday.utils.logger import get_logger

log = get_logger("agentic_browser")

@tool
def navigate_and_extract_webpage(url: str, wait_for_selector: str = None, extract_text_only: bool = True) -> str:
    """
    Agentic Web Control: Open a headless browser, navigate to a URL, wait for dynamic JS to load, and extract content.
    Use this instead of standard requests/urllib when a page relies heavily on JavaScript, React, or blocks basic scrapers.

    Args:
        url: The full HTTP/HTTPS URL to navigate to.
        wait_for_selector: (Optional) A CSS selector to wait for before extracting content, ensuring dynamic data has loaded.
        extract_text_only: If True, returns clean innerText. If False, returns raw HTML.

    Returns:
        The extracted content from the webpage.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return "Error: playwright is not installed. Please install it using 'pip install playwright'."

    async def _run_browser():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            log.info(f"Agentic Browser navigating to: {url}")
            await page.goto(url, wait_until="networkidle", timeout=30000)
            
            if wait_for_selector:
                log.info(f"Waiting for selector: {wait_for_selector}")
                await page.wait_for_selector(wait_for_selector, timeout=10000)
                
            if extract_text_only:
                content = await page.evaluate("document.body.innerText")
                # Clean up excess whitespace
                content = "\n".join([line.strip() for line in content.split("\n") if line.strip()])
            else:
                content = await page.content()
                
            await browser.close()
            return content

    try:
        # Run the async playwright event loop in a synchronous context if needed
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, _run_browser())
                    content = future.result()
            else:
                content = loop.run_until_complete(_run_browser())
        except RuntimeError:
            content = asyncio.run(_run_browser())
            
        # Truncate if massively long to save context window
        max_chars = 15000
        if len(content) > max_chars:
            return f"--- Content Extracted (Truncated) ---\n{content[:max_chars]}\n... [Content too long, truncated {len(content) - max_chars} characters]."
            
        return f"--- Content Extracted ---\n{content}"
    except Exception as e:
        log.error(f"Agentic Browser error: {e}")
        return f"Failed to navigate and extract: {e}"
