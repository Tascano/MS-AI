"""Subprocess entry point invoked by the Streamlit UI.

Streamlit reruns its script on every interaction, which is incompatible with
keeping a Playwright event loop alive. So the UI spawns this script as a
separate Python process (`python scripts/run_crawler.py <marketplace>`),
which opens its own Chromium window and exits when the user closes it.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Make `src/` importable when run as a plain script.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from fee_benchmark.crawlers import amazon, flipkart, meesho  # noqa: E402

CRAWLERS = {
    "flipkart": flipkart.shadow,
    "amazon": amazon.shadow,
    "meesho": meesho.shadow,
}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in CRAWLERS:
        print(f"Usage: python scripts/run_crawler.py [{'|'.join(CRAWLERS)}]")
        return 2
    marketplace = sys.argv[1]

    user_data_dir = Path(os.getenv("PLAYWRIGHT_USER_DATA_DIR", ".playwright")) / marketplace
    output_root = Path(os.getenv("DATA_ROOT", "data")) / "raw"

    print(f"Launching {marketplace} crawler. A Chromium window will open.")
    print("Log in if prompted, click through the rate cards, then close the window.")
    run_dir = asyncio.run(CRAWLERS[marketplace](user_data_dir, output_root))
    print(f"Captured run: {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
