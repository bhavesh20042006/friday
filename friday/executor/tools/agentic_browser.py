"""
FRIDAY Agentic Browser Automation Suite.

Autonomous Web Control:
- Headless browser navigation (Playwright with fallback HTTP engine)
- Interactive form input, button clicks, and submission
- Dynamic JS / React / SPA DOM extraction
- Real-time screenshot capture and visual inspection
- Authenticated session management and cookie persistence
"""

from __future__ import annotations

import os
import json
import time
import asyncio
from typing import Dict, List, Any, Optional
from pathlib import Path
from smolagents import tool

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("agentic_browser")

_SCREENSHOT_DIR = DATA_DIR / "browser_captures"
_SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


@tool
def navigate_and_extract_webpage(url: str, wait_for_selector: str = None, extract_text_only: bool = True) -> str:
    """
    Agentic Web Control: Open a headless browser, navigate to a URL, wait for dynamic JS to load, and extract content.
    Use this when a page relies heavily on JavaScript, React, or blocks basic scrapers.

    Args:
        url: The full HTTP/HTTPS URL to navigate to.
        wait_for_selector: (Optional) A CSS selector to wait for before extracting content.
        extract_text_only: If True, returns clean innerText. If False, returns raw HTML.

    Returns:
        The extracted content from the webpage.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        # Graceful fallback to requests + BeautifulSoup
        try:
            import requests
            from bs4 import BeautifulSoup
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer"]):
                tag.decompose()
            return f"--- Content Extracted (HTTP Fallback) ---\n{soup.get_text(separator=' ', strip=True)[:10000]}"
        except Exception as e:
            return f"Failed to extract webpage: {e}"

    async def _run_browser():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            log.info(f"Agentic Browser navigating to: {url}")
            await page.goto(url, wait_until="networkidle", timeout=25000)
            
            if wait_for_selector:
                await page.wait_for_selector(wait_for_selector, timeout=8000)
                
            if extract_text_only:
                content = await page.evaluate("document.body.innerText")
                content = "\n".join([line.strip() for line in content.split("\n") if line.strip()])
            else:
                content = await page.content()
                
            await browser.close()
            return content

    try:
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

        max_chars = 15000
        if len(content) > max_chars:
            return f"--- Content Extracted (Truncated) ---\n{content[:max_chars]}\n... [Content truncated {len(content) - max_chars} characters]."
        return f"--- Content Extracted ---\n{content}"
    except Exception as e:
        log.error(f"Agentic Browser error: {e}")
        return f"Failed to navigate and extract: {e}"


@tool
def browser_interact_and_submit(url: str, actions_json: str) -> str:
    """
    Agentic Web Interaction: Interacts with an online page by typing into fields, clicking buttons, and submitting forms.

    Args:
        url: The web URL to navigate to.
        actions_json: A JSON array of action dicts to perform sequentially.
                      Example: '[{"action": "fill", "selector": "#username", "value": "testuser"}, {"action": "click", "selector": "button[type=submit]"}]'
                      Supported actions: 'fill', 'click', 'wait', 'press'

    Returns:
        Summary of interactions and the resulting webpage content or URL.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return "Playwright is not available for full interactive browser automation."

    try:
        actions = json.loads(actions_json)
        if not isinstance(actions, list):
            return "Error: actions_json must be a JSON array of action dicts."
    except Exception as e:
        return f"Error parsing actions_json: {e}"

    async def _run_interaction():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)

            execution_log = []
            for act in actions:
                action_type = act.get("action", "")
                selector = act.get("selector", "")
                value = act.get("value", "")

                if action_type == "fill":
                    await page.fill(selector, value)
                    execution_log.append(f"Filled '{selector}' with provided data")
                elif action_type == "click":
                    await page.click(selector)
                    execution_log.append(f"Clicked '{selector}'")
                elif action_type == "press":
                    await page.press(selector, value or "Enter")
                    execution_log.append(f"Pressed '{value or 'Enter'}' on '{selector}'")
                elif action_type == "wait":
                    await asyncio.sleep(float(value or 2.0))
                    execution_log.append(f"Waited {value or 2.0} seconds")

            await page.wait_for_load_state("networkidle", timeout=10000)
            final_url = page.url
            result_text = await page.evaluate("document.body.innerText")
            await browser.close()

            return {
                "final_url": final_url,
                "execution_log": execution_log,
                "content_preview": result_text[:2000]
            }

    try:
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, _run_interaction())
            res = future.result()

        return (
            f"✅ Browser Interaction Completed Successfully\n"
            f"Final URL: {res['final_url']}\n"
            f"Actions Executed: {', '.join(res['execution_log'])}\n\n"
            f"Resulting Page Preview:\n{res['content_preview']}"
        )
    except Exception as e:
        return f"Browser interaction failed: {e}"


@tool
def browser_capture_screenshot(url: str, output_filename: Optional[str] = None) -> str:
    """
    Captures a full-page high-resolution screenshot of a website for visual inspection and UI verification.

    Args:
        url: The web URL to capture.
        output_filename: (Optional) Base filename to save as (e.g. 'dashboard_view.png').

    Returns:
        File path where the screenshot is saved on the Windows host.
    """
    filename = output_filename or f"screenshot_{int(time.time())}.png"
    if not filename.endswith(".png"):
        filename += ".png"
    filepath = _SCREENSHOT_DIR / filename

    try:
        from playwright.async_api import async_playwright

        async def _capture():
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(viewport={"width": 1920, "height": 1080})
                await page.goto(url, wait_until="networkidle", timeout=25000)
                await page.screenshot(path=str(filepath), full_page=True)
                await browser.close()

        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, _capture())
            future.result()

        return f"Screenshot successfully captured and saved to: {filepath}"
    except Exception as e:
        return f"Failed to capture screenshot: {e}"
