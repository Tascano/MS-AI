# ruff: noqa: E402
"""Cross-marketplace fee benchmark.

Open in VS Code / Cursor / Jupytext as a notebook (cells are # %% delimited),
or run as a regular script:

    python notebooks/benchmark.py
"""

# %% imports
from pathlib import Path

import pandas as pd

from fee_benchmark.io import read_dataset

PROCESSED = Path("data/processed")

# %% load every per-marketplace dataset
files = list(PROCESSED.glob("*_fees.parquet"))
print(f"Loading {len(files)} files: {[f.name for f in files]}")
df = pd.concat([read_dataset(f) for f in files], ignore_index=True) if files else pd.DataFrame()
df.head()

# %% normalize category key for cross-MP join
if not df.empty:
    df["category_key"] = df["category_path"].apply(
        lambda p: " > ".join(p) if isinstance(p, list) else str(p)
    )

# %% commission % comparison by leaf category
if not df.empty:
    commissions = df[df["fee_type"] == "commission"]
    pivot_commission = commissions.pivot_table(
        index=["category_key", "price_slab_min", "price_slab_max"],
        columns="marketplace",
        values="fee_value",
        aggfunc="mean",
    )
    pivot_commission.head(20)

# %% shipping fees by zone × weight slab
if not df.empty:
    shipping = df[df["fee_type"] == "shipping_forward"]
    pivot_ship = shipping.pivot_table(
        index=["category_key", "shipping_zone", "weight_slab_min_g", "weight_slab_max_g"],
        columns="marketplace",
        values="fee_value",
        aggfunc="mean",
    )
    pivot_ship.head(20)

# %% identify categories where Flipkart is materially more expensive than peers
if not df.empty and "flipkart" in df["marketplace"].unique():
    delta = (
        df.groupby(["category_key", "fee_type", "marketplace"])["fee_value"]
        .mean()
        .unstack("marketplace")
    )
    if "flipkart" in delta.columns:
        peers = [c for c in delta.columns if c != "flipkart"]
        if peers:
            delta["flipkart_vs_peer_avg"] = delta["flipkart"] - delta[peers].mean(axis=1)
            delta.sort_values("flipkart_vs_peer_avg", ascending=False).head(20)
