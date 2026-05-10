"""Amazon Seller Central crawler stub.

Mirror the Flipkart pattern: persistent login, capture JSON XHRs from
`sellercentral.amazon.in`, parse afterwards. Not yet wired — populate the
constants below after a first manual session.
"""

from __future__ import annotations

import re
from pathlib import Path

from .base import CapturePolicy, CrawlSession

AMAZON_HOSTS = ("sellercentral.amazon.in",)
RATE_CARD_API_PATTERN: re.Pattern[str] | None = None
EXCLUDE_PATTERN: re.Pattern[str] = re.compile(
    r"/(telemetry|metrics|csm|aax|fls)\b", re.IGNORECASE
)


def make_session(user_data_dir: Path, output_root: Path, headless: bool = False) -> CrawlSession:
    return CrawlSession(
        marketplace="amazon",
        user_data_dir=user_data_dir,
        output_root=output_root,
        policy=CapturePolicy(
            host_substrings=AMAZON_HOSTS,
            url_must_match=RATE_CARD_API_PATTERN,
            url_must_not_match=EXCLUDE_PATTERN,
        ),
        headless=headless,
    )


async def shadow(
    user_data_dir: Path,
    output_root: Path,
    start_url: str = "https://sellercentral.amazon.in/",
) -> Path:
    return await make_session(user_data_dir, output_root).run(start_url)
