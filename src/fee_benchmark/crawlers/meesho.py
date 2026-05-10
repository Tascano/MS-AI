"""Meesho Supplier Panel crawler stub. See amazon.py for the pattern."""

from __future__ import annotations

import re
from pathlib import Path

from .base import CapturePolicy, CrawlSession

MEESHO_HOSTS = ("supplier.meesho.com", "supplierapi.meesho.com")
RATE_CARD_API_PATTERN: re.Pattern[str] | None = None
EXCLUDE_PATTERN: re.Pattern[str] = re.compile(
    r"/(telemetry|metrics|track|beacon)\b", re.IGNORECASE
)


def make_session(user_data_dir: Path, output_root: Path, headless: bool = False) -> CrawlSession:
    return CrawlSession(
        marketplace="meesho",
        user_data_dir=user_data_dir,
        output_root=output_root,
        policy=CapturePolicy(
            host_substrings=MEESHO_HOSTS,
            url_must_match=RATE_CARD_API_PATTERN,
            url_must_not_match=EXCLUDE_PATTERN,
        ),
        headless=headless,
    )


async def shadow(
    user_data_dir: Path,
    output_root: Path,
    start_url: str = "https://supplier.meesho.com/",
) -> Path:
    return await make_session(user_data_dir, output_root).run(start_url)
