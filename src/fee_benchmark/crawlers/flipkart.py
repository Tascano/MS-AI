"""Flipkart seller-portal crawler.

Two modes:

  * shadow  — opens the portal, you log in + click around the Rate Card
              page yourself; every JSON XHR from seller.flipkart.com gets
              dumped to disk. Good for first-time discovery and for portals
              whose DOM/endpoints change frequently.

  * walk    — programmatically iterates the category tree. Requires the
              CATEGORY_NAV_SELECTORS / RATE_CARD_API_PATTERN constants below
              to be filled in after observing the live portal once. Until
              then, prefer `shadow`.

Login is handled by Chromium's persistent context: the first run prompts you
to log in (and solve OTP) interactively, after which the session cookie is
reused on every subsequent run.
"""

from __future__ import annotations

import re
from pathlib import Path

from playwright.async_api import Page

from .base import CapturePolicy, CrawlSession

FLIPKART_HOSTS = ("seller.flipkart.com", "sellerapi.flipkart.com")

# Tighten these once you've observed the actual rate-card endpoints in DevTools.
# Until then we capture every JSON XHR on the seller hosts and let the parser
# decide what's useful.
RATE_CARD_API_PATTERN: re.Pattern[str] | None = None  # e.g. re.compile(r"/rate-?card|/fee")
EXCLUDE_PATTERN: re.Pattern[str] = re.compile(
    r"/(telemetry|analytics|metrics|track|beacon|pixel)\b", re.IGNORECASE
)

# Selectors for the `walk` mode. Empty until you inspect the live portal —
# the README explains how to fill these in safely.
CATEGORY_NAV_SELECTORS: dict[str, str] = {
    # "category_dropdown": "button[data-testid='rate-card-category']",
    # "category_option":   "li[role='option']",
    # "subcategory_dropdown": "...",
}


def make_session(
    user_data_dir: Path,
    output_root: Path,
    headless: bool = False,
) -> CrawlSession:
    policy = CapturePolicy(
        host_substrings=FLIPKART_HOSTS,
        url_must_match=RATE_CARD_API_PATTERN,
        url_must_not_match=EXCLUDE_PATTERN,
    )
    return CrawlSession(
        marketplace="flipkart",
        user_data_dir=user_data_dir,
        output_root=output_root,
        policy=policy,
        headless=headless,
    )


async def shadow(
    user_data_dir: Path,
    output_root: Path,
    start_url: str = "https://seller.flipkart.com/",
) -> Path:
    """Open the portal and let the user navigate; we just capture XHR JSON."""
    session = make_session(user_data_dir, output_root, headless=False)
    return await session.run(start_url)


async def walk(
    user_data_dir: Path,
    output_root: Path,
    rate_card_url: str,
) -> Path:
    """Iterate categories programmatically. Requires CATEGORY_NAV_SELECTORS."""
    if not CATEGORY_NAV_SELECTORS:
        raise RuntimeError(
            "CATEGORY_NAV_SELECTORS is empty. Run `fb crawl flipkart --shadow` first, "
            "use DevTools to identify the dropdown selectors on the Rate Card page, "
            "then populate the constants in crawlers/flipkart.py."
        )

    session = make_session(user_data_dir, output_root, headless=False)

    async def interact(page: Page) -> None:
        await page.goto(rate_card_url, wait_until="networkidle")
        cat_dropdown = CATEGORY_NAV_SELECTORS["category_dropdown"]
        cat_option = CATEGORY_NAV_SELECTORS["category_option"]

        await page.click(cat_dropdown)
        options = await page.locator(cat_option).all()
        category_labels = [await o.inner_text() for o in options]
        await page.keyboard.press("Escape")

        for label in category_labels:
            await page.click(cat_dropdown)
            await page.get_by_role("option", name=label).click()
            await page.wait_for_load_state("networkidle")
            # Subcategory iteration would mirror this block — wire it once
            # the live DOM is known.

    return await session.run(rate_card_url, interact=interact)
