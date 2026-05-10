"""Shared crawler primitives.

Each marketplace crawler launches a persistent Playwright context (so the user
only goes through login + 2FA once), opens the rate-card pages, and tees every
matching XHR/fetch response onto disk under data/raw/<marketplace>/<run_id>/.

Parsing is a separate stage that consumes those raw artifacts. Splitting
capture from parse means we can re-derive results when a parser bug is found
without re-hitting the portal.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Awaitable, Callable

from playwright.async_api import BrowserContext, Page, Response, async_playwright


def _slugify(url: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", url)[:120].strip("_")


@dataclass
class CapturePolicy:
    """Decides which responses to persist. Default: all JSON XHRs on the host."""

    host_substrings: tuple[str, ...]
    content_type_substrings: tuple[str, ...] = ("application/json",)
    url_must_match: re.Pattern[str] | None = None
    url_must_not_match: re.Pattern[str] | None = None

    def accepts(self, response: Response) -> bool:
        url = response.url
        if not any(h in url for h in self.host_substrings):
            return False
        if self.url_must_not_match and self.url_must_not_match.search(url):
            return False
        if self.url_must_match and not self.url_must_match.search(url):
            return False
        ct = (response.headers or {}).get("content-type", "")
        return any(c in ct for c in self.content_type_substrings)


@dataclass
class CrawlSession:
    marketplace: str
    user_data_dir: Path
    output_root: Path
    policy: CapturePolicy
    headless: bool = False
    run_id: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))

    @property
    def run_dir(self) -> Path:
        return self.output_root / self.marketplace / self.run_id

    async def _attach(self, page: Page) -> None:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        index_path = self.run_dir / "_index.jsonl"

        async def on_response(resp: Response) -> None:
            if not self.policy.accepts(resp):
                return
            try:
                body = await resp.body()
            except Exception:
                return
            ts = datetime.now(timezone.utc).strftime("%H%M%S_%f")
            fname = f"{ts}__{_slugify(resp.url)}.json"
            (self.run_dir / fname).write_bytes(body)
            with index_path.open("a", encoding="utf-8") as f:
                f.write(
                    json.dumps(
                        {
                            "ts": datetime.now(timezone.utc).isoformat(),
                            "url": resp.url,
                            "status": resp.status,
                            "method": resp.request.method,
                            "file": fname,
                        }
                    )
                    + "\n"
                )

        page.on("response", lambda r: _ensure_awaited(on_response(r)))

    async def run(
        self,
        start_url: str,
        interact: Callable[[Page], Awaitable[None]] | None = None,
    ) -> Path:
        """Launch the persistent browser, navigate, and (optionally) drive interactions.

        If `interact` is None we just hold the browser open until the user closes
        the window — useful for "shadow capture" mode where the human navigates
        the rate card by hand and we silently dump every XHR JSON.
        """
        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        async with async_playwright() as p:
            ctx: BrowserContext = await p.chromium.launch_persistent_context(
                user_data_dir=str(self.user_data_dir),
                headless=self.headless,
                viewport={"width": 1440, "height": 900},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()
            await self._attach(page)
            await page.goto(start_url, wait_until="domcontentloaded")

            if interact is not None:
                await interact(page)
            else:
                # Block until the user closes the browser window.
                close_event = ctx.wait_for_event("close")
                await close_event

            await ctx.close()
        return self.run_dir


def _ensure_awaited(coro):
    # Playwright's sync `.on(...)` accepts a callable returning a coroutine;
    # we schedule it on the current loop without awaiting to avoid blocking
    # the response pipeline.
    import asyncio

    asyncio.ensure_future(coro)
