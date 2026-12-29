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


@tool
def audit_live_webpage(url: str, wait_ms: int = 1500, capture_screenshot: bool = True) -> str:
    """
    Full Antigravity-grade browser verification audit:
    Opens a URL in headless Chromium, records all JS console errors, uncaught page exceptions,
    failed network requests or HTTP >= 400 responses, visible text summary, and optionally captures
    a full-page screenshot under data/browser_captures/.

    Args:
        url: Full HTTP/HTTPS URL to audit (e.g. 'http://127.0.0.1:5000').
        wait_ms: Milliseconds to wait after load for async telemetry/polling calls to settle.
        capture_screenshot: Save a visual screenshot PNG when True.

    Returns:
        Structured markdown audit report with HTTP errors, console errors, page title, and screenshot path.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return "Playwright is not installed; install playwright + chromium to audit live pages."

    screenshot_path = _SCREENSHOT_DIR / f"audit_{int(time.time())}.png"

    async def _audit():
        console_errors: List[str] = []
        page_errors: List[str] = []
        http_errors: List[str] = []
        total_requests = 0

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1440, "height": 900})

            page.on(
                "console",
                lambda msg: console_errors.append(f"[{msg.type}] {msg.text}")
                if msg.type in ("error",)
                else None,
            )
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            def _on_response(resp):
                nonlocal total_requests
                total_requests += 1
                if resp.status >= 400:
                    http_errors.append(f"{resp.status} {resp.url}")

            page.on("response", _on_response)
            page.on(
                "requestfailed",
                lambda req: http_errors.append(
                    f"FAILED {req.url} ({req.failure})"
                ),
            )

            await page.goto(url, wait_until="domcontentloaded", timeout=25000)
            await page.wait_for_timeout(max(200, min(10000, int(wait_ms))))
            title = await page.title()
            body_preview = await page.evaluate("document.body ? document.body.innerText.slice(0, 1200) : ''")
            if capture_screenshot:
                await page.screenshot(path=str(screenshot_path), full_page=True)
            await browser.close()

        return {
            "title": title,
            "total_requests": total_requests,
            "http_errors": http_errors,
            "console_errors": console_errors,
            "page_errors": page_errors,
            "body_preview": body_preview.strip(),
        }

    try:
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor() as pool:
            res = pool.submit(asyncio.run, _audit()).result()

        return (
            f"# Live Webpage Audit: {url}\n\n"
            f"- **Title:** {res['title']}\n"
            f"- **Total Responses Seen:** {res['total_requests']}\n"
            f"- **HTTP / Network Errors ({len(res['http_errors'])}):** "
            f"{', '.join(res['http_errors'][:15]) if res['http_errors'] else 'None'}\n"
            f"- **Console Errors ({len(res['console_errors'])}):** "
            f"{' | '.join(res['console_errors'][:10]) if res['console_errors'] else 'None'}\n"
            f"- **Uncaught Page Errors ({len(res['page_errors'])}):** "
            f"{' | '.join(res['page_errors'][:10]) if res['page_errors'] else 'None'}\n"
            f"- **Screenshot:** {screenshot_path if capture_screenshot else 'Skipped'}\n\n"
            f"## Visible Text Preview\n{res['body_preview']}"
        )
    except Exception as e:
        return f"Webpage audit failed for {url}: {e}"


@tool
def verify_interactive_app(
    url: str,
    actions_json: str = "[]",
    assert_text: str = "",
    check_canvas: bool = True,
    wait_ms: int = 1200,
) -> str:
    """
    End-to-end interactive App & Game verifier using headless Chromium.
    Drives clicks, typing, and keyboard gameplay controls, asserts visible text or
    non-empty <canvas> rendering, and checks for zero console/page/HTTP errors.

    Args:
        url: Local or remote URL to test (e.g. 'http://127.0.0.1:5175/').
        actions_json: JSON array of actions: [{"action": "click|fill|press|wait|keyhold", "selector": "...", "value": "..."}].
        assert_text: Optional substring expected in document.body.innerText after actions run.
        check_canvas: When True, verifies any <canvas> element renders non-blank pixels.
        wait_ms: Milliseconds to wait after load and after actions.

    Returns:
        Structured PASS/FAIL verification report with evidence and screenshot path.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return "Playwright is not available for interactive verification."

    try:
        actions = json.loads(actions_json) if actions_json else []
        if not isinstance(actions, list):
            return "Error: actions_json must be a JSON array."
    except Exception as e:
        return f"Error parsing actions_json: {e}"

    shot_path = _SCREENSHOT_DIR / f"verify_app_{int(time.time())}.png"

    async def _run():
        console_errors: List[str] = []
        page_errors: List[str] = []
        http_errors: List[str] = []
        action_log: List[str] = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1440, "height": 900})
            page.on(
                "console",
                lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None,
            )
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            page.on("response", lambda resp: http_errors.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)

            await page.goto(url, wait_until="domcontentloaded", timeout=25000)
            await page.wait_for_timeout(max(200, min(8000, int(wait_ms))))

            for act in actions:
                atype = str(act.get("action", "")).lower()
                sel = str(act.get("selector", ""))
                val = str(act.get("value", ""))
                if atype == "click" and sel:
                    await page.click(sel, timeout=5000)
                    action_log.append(f"click {sel}")
                elif atype == "fill" and sel:
                    await page.fill(sel, val, timeout=5000)
                    action_log.append(f"fill {sel}")
                elif atype == "press":
                    key = val or "Enter"
                    if sel:
                        await page.press(sel, key, timeout=5000)
                    else:
                        await page.keyboard.press(key)
                    action_log.append(f"press {key}")
                elif atype == "keyhold":
                    key = val or "ArrowRight"
                    hold_ms = int(act.get("duration_ms", 250))
                    await page.keyboard.down(key)
                    await page.wait_for_timeout(hold_ms)
                    await page.keyboard.up(key)
                    action_log.append(f"keyhold {key} ({hold_ms}ms)")
                elif atype == "wait":
                    ms = int(float(val or 0.5) * 1000)
                    await page.wait_for_timeout(min(5000, ms))
                    action_log.append(f"wait {ms}ms")

            if actions:
                await page.wait_for_timeout(500)

            title = await page.title()
            body_text = await page.evaluate("document.body ? document.body.innerText : ''")
            canvas_info = None
            if check_canvas:
                canvas_info = await page.evaluate(
                    """() => {
                        const c = document.querySelector('canvas');
                        if (!c) return { present: false };
                        const rect = c.getBoundingClientRect();
                        let nonZero = false;
                        try {
                            const ctx = c.getContext('2d');
                            if (ctx && c.width > 0 && c.height > 0) {
                                const data = ctx.getImageData(0, 0, Math.min(c.width, 64), Math.min(c.height, 64)).data;
                                for (let i = 0; i < data.length; i += 4) {
                                    if (data[i] + data[i+1] + data[i+2] + data[i+3] > 0) { nonZero = true; break; }
                                }
                            } else {
                                nonZero = rect.width > 0 && rect.height > 0;
                            }
                        } catch {
                            nonZero = rect.width > 0 && rect.height > 0;
                        }
                        return { present: true, width: c.width, height: c.height, rendered: nonZero };
                    }"""
                )

            await page.screenshot(path=str(shot_path), full_page=True)
            await browser.close()

        text_ok = True if not assert_text else (assert_text.lower() in body_text.lower())
        canvas_ok = True if (not canvas_info or not canvas_info.get("present")) else bool(canvas_info.get("rendered"))
        passed = not console_errors and not page_errors and not http_errors and text_ok and canvas_ok

        return {
            "passed": passed,
            "title": title,
            "action_log": action_log,
            "text_ok": text_ok,
            "canvas_info": canvas_info,
            "http_errors": http_errors,
            "console_errors": console_errors,
            "page_errors": page_errors,
            "body_preview": body_text.strip()[:800],
        }

    try:
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor() as pool:
            res = pool.submit(asyncio.run, _run()).result()

        status = "PASSED" if res["passed"] else "FAILED"
        return (
            f"# Interactive App/Game Verification: {status}\n\n"
            f"- **URL:** {url}\n"
            f"- **Title:** {res['title']}\n"
            f"- **Actions Run:** {', '.join(res['action_log']) or 'Initial load check'}\n"
            f"- **Expected Text Check:** {'OK' if res['text_ok'] else 'MISSING: ' + assert_text}\n"
            f"- **Canvas Render Check:** {json.dumps(res['canvas_info'])}\n"
            f"- **HTTP Errors:** {res['http_errors'] or 'None'}\n"
            f"- **Console Errors:** {res['console_errors'] or 'None'}\n"
            f"- **Page Errors:** {res['page_errors'] or 'None'}\n"
            f"- **Screenshot:** {shot_path}\n\n"
            f"## Visible Content\n{res['body_preview']}"
        )
    except Exception as e:
        return f"Interactive verification failed: {e}"


# =============================================================================
# PERSISTENT STATEFUL BROWSER SESSIONS (MULTI-STEP AUTH / TAB / COOKIE RETENTION)
# =============================================================================

import concurrent.futures
import threading
import uuid


class _BrowserSessionManager:
    """Runs one dedicated asyncio loop thread holding live Playwright browser sessions across tool calls."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._pw_cm: Any = None
        self._pw: Any = None
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._loop and self._thread and self._thread.is_alive():
                return self._loop
            ready = threading.Event()

            def _runner() -> None:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                self._loop = loop
                ready.set()
                loop.run_forever()

            self._thread = threading.Thread(target=_runner, daemon=True, name="FRIDAY-BrowserLoop")
            self._thread.start()
            ready.wait(timeout=5)
            assert self._loop is not None
            return self._loop

    def _submit(self, coro: Any, timeout: float = 45.0) -> Any:
        loop = self._ensure_loop()
        fut = asyncio.run_coroutine_threadsafe(coro, loop)
        return fut.result(timeout=timeout)

    async def _ensure_pw(self):
        if self._pw is None:
            from playwright.async_api import async_playwright
            self._pw_cm = async_playwright()
            self._pw = await self._pw_cm.__aenter__()
        return self._pw

    async def _open(self, url: str, session_id: str, width: int, height: int) -> Dict[str, Any]:
        pw = await self._ensure_pw()
        sid = session_id.strip() or f"br_{uuid.uuid4().hex[:8]}"
        if sid in self._sessions:
            await self._close(sid)
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": int(width), "height": int(height)})
        page = await context.new_page()
        console_errors: List[str] = []
        http_errors: List[str] = []
        page.on("console", lambda m: console_errors.append(m.text[:240]) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))
        page.on("response", lambda r: http_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

        await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(800)
        shot = _SCREENSHOT_DIR / f"session_{sid}_init.png"
        await page.screenshot(path=str(shot), full_page=True)
        title = await page.title()
        text = await page.evaluate("document.body ? document.body.innerText.slice(0, 1500) : ''")
        self._sessions[sid] = {
            "browser": browser,
            "context": context,
            "page": page,
            "console_errors": console_errors,
            "http_errors": http_errors,
        }
        return {
            "session_id": sid,
            "url": page.url,
            "title": title,
            "screenshot": str(shot),
            "console_errors": console_errors[-10:],
            "http_errors": http_errors[-10:],
            "text_preview": text.strip(),
        }

    async def _act(self, sid: str, actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        rec = self._sessions.get(sid)
        if not rec:
            raise KeyError(f"Browser session '{sid}' not found or already closed.")
        page = rec["page"]
        logs: List[str] = []
        eval_results: List[Any] = []
        for act in actions:
            atype = str(act.get("action", "")).lower()
            sel = str(act.get("selector", ""))
            val = str(act.get("value", ""))
            if atype == "goto" and val:
                await page.goto(val, wait_until="domcontentloaded", timeout=25000)
                logs.append(f"goto {val}")
            elif atype == "click" and sel:
                await page.click(sel, timeout=6000)
                logs.append(f"click {sel}")
            elif atype == "fill" and sel:
                await page.fill(sel, val, timeout=6000)
                logs.append(f"fill {sel}")
            elif atype == "press":
                key = val or "Enter"
                if sel:
                    await page.press(sel, key, timeout=6000)
                else:
                    await page.keyboard.press(key)
                logs.append(f"press {key}")
            elif atype == "wait":
                ms = max(50, min(8000, int(float(val or 0.5) * 1000)))
                await page.wait_for_timeout(ms)
                logs.append(f"wait {ms}ms")
            elif atype == "eval" and val:
                eval_results.append(await page.evaluate(val))
                logs.append("eval")
        await page.wait_for_timeout(400)
        shot = _SCREENSHOT_DIR / f"session_{sid}_{int(time.time() * 1000)}.png"
        await page.screenshot(path=str(shot), full_page=True)
        return {
            "session_id": sid,
            "url": page.url,
            "title": await page.title(),
            "actions_log": logs,
            "eval_results": eval_results,
            "screenshot": str(shot),
            "console_errors": rec["console_errors"][-10:],
            "http_errors": rec["http_errors"][-10:],
            "text_preview": (await page.evaluate("document.body ? document.body.innerText.slice(0, 1500) : ''")).strip(),
        }

    async def _close(self, sid: str) -> bool:
        rec = self._sessions.pop(sid, None)
        if not rec:
            return False
        try:
            await rec["context"].close()
        except Exception:
            pass
        try:
            await rec["browser"].close()
        except Exception:
            pass
        return True

    def open_session(self, url: str, session_id: str = "", width: int = 1440, height: int = 900) -> Dict[str, Any]:
        return self._submit(self._open(url, session_id, width, height))

    def act(self, session_id: str, actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self._submit(self._act(session_id, actions))

    def close_session(self, session_id: str) -> bool:
        return self._submit(self._close(session_id))


_SESSION_MANAGER = _BrowserSessionManager()


@tool
def browser_open_session(url: str, session_id: str = "", width: int = 1440, height: int = 900) -> str:
    """
    Open a persistent Playwright browser session that retains cookies, localStorage, and DOM state
    across multiple follow-up browser_session_act calls.

    Args:
        url: URL to navigate to initially.
        session_id: Optional session identifier (auto-generated if empty).
        width: Viewport width (default 1440).
        height: Viewport height (default 900).

    Returns:
        JSON session descriptor with session_id, title, screenshot path, errors, and page preview.
    """
    try:
        res = _SESSION_MANAGER.open_session(url=url, session_id=session_id, width=width, height=height)
        return json.dumps(res, indent=2)
    except Exception as exc:
        return f"Failed to open browser session: {exc}"


@tool
def browser_session_act(session_id: str, actions_json: str = "[]") -> str:
    """
    Execute actions inside an already-open persistent browser session without losing state.
    Supported action types: 'goto', 'click', 'fill', 'press', 'wait', 'eval'.

    Args:
        session_id: Active session_id from browser_open_session.
        actions_json: JSON array of actions, e.g. '[{"action":"click","selector":"#save"},{"action":"eval","value":"document.title"}]'.

    Returns:
        JSON update with final URL, eval results, console/HTTP errors, screenshot path, and DOM preview.
    """
    try:
        actions = json.loads(actions_json) if actions_json.strip() else []
        if not isinstance(actions, list):
            return "Error: actions_json must be a JSON array."
        res = _SESSION_MANAGER.act(session_id=session_id.strip(), actions=actions)
        return json.dumps(res, indent=2, default=str)
    except Exception as exc:
        return f"Browser session action failed: {exc}"


@tool
def browser_close_session(session_id: str) -> str:
    """
    Close an open persistent browser session cleanly and release Playwright resources.

    Args:
        session_id: Active session_id returned by browser_open_session.

    Returns:
        Confirmation message.
    """
    try:
        closed = _SESSION_MANAGER.close_session(session_id.strip())
        return f"Closed browser session '{session_id}'." if closed else f"Session '{session_id}' was not active."
    except Exception as exc:
        return f"Failed to close session '{session_id}': {exc}"

