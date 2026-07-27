import base64
import logging
from playwright.async_api import async_playwright

log = logging.getLogger("forgekit.browser")


class BrowserService:
    def __init__(self):
        self._playwright = None
        self._browser = None

    async def _ensure_browser(self):
        if self._browser is None or not self._browser.is_connected():
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=True)
        return self._browser

    async def screenshot(self, url: str, width: int = 1280, height: int = 720) -> dict:
        try:
            browser = await self._ensure_browser()
            page = await browser.new_page(viewport={"width": width, "height": height})
            await page.goto(url, wait_until="networkidle", timeout=30000)
            raw = await page.screenshot(full_page=False, type="png")
            await page.close()
            return {"success": True, "image": base64.b64encode(raw).decode(), "width": width, "height": height}
        except Exception as e:
            log.error("Screenshot failed: %s", e)
            return {"success": False, "error": str(e)}

    async def evaluate_js(self, url: str, script: str) -> dict:
        try:
            browser = await self._ensure_browser()
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)
            result = await page.evaluate(script)
            await page.close()
            return {"success": True, "result": result}
        except Exception as e:
            log.error("JS eval failed: %s", e)
            return {"success": False, "error": str(e)}

    async def test_url(self, url: str, checks: list[dict]) -> dict:
        results = []
        try:
            browser = await self._ensure_browser()
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)

            for check in checks:
                ctype = check.get("type", "")
                value = check.get("value", "")
                passed = False
                detail = ""

                try:
                    if ctype == "selector":
                        el = await page.query_selector(value)
                        passed = el is not None
                        detail = f"Selector '{value}' {'found' if passed else 'not found'}"
                    elif ctype == "text":
                        content = await page.text_content("body") or ""
                        passed = value in content
                        detail = f"Text '{value}' {'found' if passed else 'not found'}"
                    elif ctype == "status_code":
                        resp = await page.goto(url, wait_until="networkidle", timeout=30000)
                        passed = resp.status == int(value)
                        detail = f"Status {resp.status} (expected {value})"
                    elif ctype == "no_errors":
                        errors = []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        await page.wait_for_timeout(1000)
                        passed = len(errors) == 0
                        detail = f"{len(errors)} errors found" if errors else "No errors"
                    else:
                        detail = f"Unknown check type: {ctype}"
                except Exception as exc:
                    detail = str(exc)

                results.append({"type": ctype, "value": value, "passed": passed, "detail": detail})

            await page.close()
            return {"success": True, "results": results, "all_passed": all(r["passed"] for r in results)}
        except Exception as e:
            log.error("Test failed: %s", e)
            return {"success": False, "error": str(e), "results": results}

    async def get_console_logs(self, url: str, duration: float = 3.0) -> dict:
        logs = []
        try:
            browser = await self._ensure_browser()
            page = await browser.new_page()
            page.on("console", lambda msg: logs.append({"type": msg.type, "text": msg.text}))
            page.on("pageerror", lambda err: logs.append({"type": "error", "text": str(err)}))
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(int(duration * 1000))
            await page.close()
            return {"success": True, "logs": logs, "count": len(logs)}
        except Exception as e:
            log.error("Console logs failed: %s", e)
            return {"success": False, "error": str(e), "logs": logs}

    async def close(self):
        try:
            if self._browser:
                await self._browser.close()
                self._browser = None
            if self._playwright:
                await self._playwright.stop()
                self._playwright = None
        except Exception as e:
            log.error("Browser close failed: %s", e)


browser = BrowserService()
