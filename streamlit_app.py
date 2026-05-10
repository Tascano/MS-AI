"""Streamlit UI for the marketplace fee benchmarking toolkit.

Five tabs walk a non-technical user through the full pipeline:

  1. Home / instructions
  2. Capture  — opens a real Chromium window so the user logs in and clicks
                 through the seller portal; the crawler captures rate-card
                 JSON in the background.
  3. Parse    — turns captured JSON into a normalized table.
  4. View     — preview + download CSV / Excel / Parquet.
  5. Benchmark — side-by-side comparison across marketplaces.

Run with: `streamlit run streamlit_app.py`
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from fee_benchmark import io as fb_io  # noqa: E402
from fee_benchmark.parsers import flipkart as flipkart_parser  # noqa: E402

DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"

MARKETPLACES = ["flipkart", "amazon", "meesho"]
PARSERS = {"flipkart": flipkart_parser.parse_run}

st.set_page_config(
    page_title="Marketplace Fee Benchmark",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)


# ----------------------------- helpers --------------------------------------

def list_runs(marketplace: str) -> list[Path]:
    base = DATA_RAW / marketplace
    if not base.exists():
        return []
    return sorted([p for p in base.iterdir() if p.is_dir()], reverse=True)


def run_summary(run_dir: Path) -> dict:
    index = run_dir / "_index.jsonl"
    captures = list(run_dir.glob("*.json"))
    urls: list[str] = []
    if index.exists():
        for line in index.read_text(encoding="utf-8").splitlines():
            try:
                urls.append(json.loads(line)["url"])
            except (json.JSONDecodeError, KeyError):
                continue
    return {
        "run_id": run_dir.name,
        "captures": len(captures),
        "unique_urls": len(set(urls)),
        "size_kb": round(sum(p.stat().st_size for p in captures) / 1024, 1),
    }


def list_processed_files() -> list[Path]:
    if not DATA_PROCESSED.exists():
        return []
    return sorted(
        [p for p in DATA_PROCESSED.glob("*_fees.parquet")],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


# ----------------------------- sidebar --------------------------------------

st.sidebar.title("Fee Benchmark")
page = st.sidebar.radio(
    "Steps",
    [
        "Home",
        "1. Capture rate cards",
        "2. Parse captures",
        "3. View & download data",
        "4. Benchmark across marketplaces",
    ],
)
st.sidebar.markdown("---")
st.sidebar.caption(
    "Each step depends on the previous one. Run them in order the first time."
)
st.sidebar.markdown(
    "**Need help?** Open `GETTING_STARTED_WINDOWS.md` in the project folder."
)


# ----------------------------- Home -----------------------------------------

if page == "Home":
    st.title("Marketplace Fee Benchmarking")
    st.markdown(
        """
This tool collects seller fees (commission, shipping, fixed/collection,
return charges, storage, etc.) from marketplace seller portals and turns
them into a single comparable table.

### Important — about logins
This app **does not store your password**. When you click *Open browser*
in step 1, a real Chromium window opens at `seller.flipkart.com` and you
log in there yourself, exactly like you would in your normal browser.
Flipkart sees your login; this app only sees the rate-card pages it shows
you afterwards. The same applies to Amazon Seller Central and Meesho
Supplier Panel.

### What you need before starting
1. A **Flipkart Seller account** that you own or are authorized to use.
   Sign up at https://seller.flipkart.com if you don't have one.
2. The phone or email used for OTP / 2-factor login on that account.
3. About 10 minutes for the first capture run.

### Workflow
1. **Capture** — open the seller portal, log in, click through every
   category's rate card. The app records them silently.
2. **Parse** — turn the captured pages into a clean table.
3. **View & download** — browse / download CSV or Excel.
4. **Benchmark** — repeat for Amazon and Meesho, then compare.
"""
    )


# ----------------------------- 1. Capture -----------------------------------

elif page == "1. Capture rate cards":
    st.title("Step 1 — Capture rate cards")

    st.markdown(
        """
Pick a marketplace and click **Open browser**. A Chromium window will
appear. Steps inside that window:

1. Log in (handle OTP if asked).
2. Navigate to the **Rate Card** section
   (Flipkart: *Growth → Rate Card*).
3. Click through every category / sub-category whose fees you want.
4. **Close the Chromium window** when done.

The next time you capture, you stay logged in — no OTP again unless
your session expires.
"""
    )

    marketplace = st.selectbox("Marketplace", MARKETPLACES, index=0)

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("Open browser & start capture", type="primary"):
            script = ROOT / "scripts" / "run_crawler.py"
            try:
                subprocess.Popen(
                    [sys.executable, str(script), marketplace],
                    cwd=str(ROOT),
                )
                st.success(
                    f"A Chromium window for **{marketplace}** is opening. "
                    "Log in there, click through the rate cards, then close the window."
                )
                st.info(
                    "You can come back to this page after closing the browser — your "
                    "captured run will appear below."
                )
            except FileNotFoundError:
                st.error(
                    "Could not find Python. Are you running this from the project's "
                    "virtual environment? See GETTING_STARTED_WINDOWS.md."
                )

    st.markdown("---")
    st.subheader(f"Existing runs for {marketplace}")
    runs = list_runs(marketplace)
    if not runs:
        st.write("_No runs yet — capture your first one above._")
    else:
        st.dataframe(
            pd.DataFrame([run_summary(r) for r in runs]),
            use_container_width=True,
            hide_index=True,
        )


# ----------------------------- 2. Parse -------------------------------------

elif page == "2. Parse captures":
    st.title("Step 2 — Parse captured data into a table")
    st.markdown(
        "Pick a captured run from step 1 and turn it into a clean dataset of fee rows."
    )

    marketplace = st.selectbox("Marketplace", MARKETPLACES, index=0)
    if marketplace not in PARSERS:
        st.warning(
            f"A parser for **{marketplace}** isn't implemented yet. "
            "Capture data first; we'll add the parser based on what comes back."
        )
    else:
        runs = list_runs(marketplace)
        if not runs:
            st.info(f"No captured runs found under `data/raw/{marketplace}/`. "
                    "Go to **Step 1** first.")
        else:
            options = {r.name: r for r in runs}
            run_id = st.selectbox("Run to parse", list(options.keys()))
            snapshot = st.date_input("Snapshot date (when the rates are valid)", value=date.today())
            stem = st.text_input("Output filename stem", value=f"{marketplace}_fees")

            if st.button("Parse this run", type="primary"):
                with st.spinner("Parsing..."):
                    rows = PARSERS[marketplace](options[run_id], snapshot=snapshot)
                if not rows:
                    st.warning(
                        "No fee rows extracted. The captured payloads probably don't "
                        "match the parser heuristics yet. Open the run folder under "
                        "`data/raw/{}/{}/` and share a sample so the parser can be tightened."
                        .format(marketplace, run_id)
                    )
                else:
                    paths = fb_io.write_dataset(rows, DATA_PROCESSED, stem)
                    st.success(
                        f"Extracted **{len(rows)} fee rows**. Saved as CSV, Parquet, "
                        "and Excel under `data/processed/`."
                    )
                    for label, p in paths.items():
                        st.code(f"{label.upper()}: {p}")


# ----------------------------- 3. View --------------------------------------

elif page == "3. View & download data":
    st.title("Step 3 — View & download")
    files = list_processed_files()
    if not files:
        st.info("No parsed datasets yet. Run **Step 2** first.")
    else:
        chosen = st.selectbox(
            "Dataset",
            files,
            format_func=lambda p: f"{p.stem}  ({p.stat().st_size // 1024} KB)",
        )
        df = fb_io.read_dataset(chosen)
        st.write(f"**{len(df)} rows × {len(df.columns)} columns**")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            mp_filter = st.multiselect(
                "Marketplace", sorted(df["marketplace"].dropna().unique()),
                default=list(sorted(df["marketplace"].dropna().unique())),
            )
        with col2:
            ft_filter = st.multiselect(
                "Fee type", sorted(df["fee_type"].dropna().unique()),
                default=list(sorted(df["fee_type"].dropna().unique())),
            )
        with col3:
            cats = sorted({c for path in df["category_path"].dropna() for c in (path if isinstance(path, list) else [])})
            cat_filter = st.multiselect("Category contains", cats)
        with col4:
            search = st.text_input("Search subtype/notes")

        f = df[df["marketplace"].isin(mp_filter) & df["fee_type"].isin(ft_filter)]
        if cat_filter:
            f = f[f["category_path"].apply(
                lambda p: isinstance(p, list) and any(c in p for c in cat_filter)
            )]
        if search:
            mask = (
                f["fee_subtype"].astype(str).str.contains(search, case=False, na=False)
                | f["notes"].astype(str).str.contains(search, case=False, na=False)
            )
            f = f[mask]

        st.dataframe(f, use_container_width=True, hide_index=True)

        st.markdown("### Download")
        d1, d2, d3 = st.columns(3)
        with d1:
            st.download_button(
                "Download CSV",
                data=f.to_csv(index=False).encode("utf-8"),
                file_name=f"{chosen.stem}_filtered.csv",
                mime="text/csv",
            )
        with d2:
            xlsx_path = chosen.with_suffix(".xlsx")
            if xlsx_path.exists():
                st.download_button(
                    "Download Excel (full dataset)",
                    data=xlsx_path.read_bytes(),
                    file_name=xlsx_path.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
        with d3:
            st.download_button(
                "Download Parquet",
                data=chosen.read_bytes(),
                file_name=chosen.name,
                mime="application/octet-stream",
            )


# ----------------------------- 4. Benchmark ---------------------------------

elif page == "4. Benchmark across marketplaces":
    st.title("Step 4 — Side-by-side benchmark")

    files = list_processed_files()
    if len(files) < 2:
        st.info(
            "Benchmarking needs at least two parsed datasets (e.g. one for "
            "Flipkart and one for Amazon). Run **Step 1 → 2** for each "
            "marketplace, then come back here."
        )
    else:
        chosen = st.multiselect(
            "Datasets to compare",
            files,
            default=files,
            format_func=lambda p: p.stem,
        )
        if len(chosen) >= 2:
            df = pd.concat([fb_io.read_dataset(p) for p in chosen], ignore_index=True)
            df["category_key"] = df["category_path"].apply(
                lambda p: " > ".join(p) if isinstance(p, list) else str(p)
            )

            fee_type = st.selectbox(
                "Fee type to compare",
                sorted(df["fee_type"].dropna().unique()),
            )
            sub = df[df["fee_type"] == fee_type]

            pivot = sub.pivot_table(
                index=["category_key", "fee_subtype", "fee_unit",
                       "shipping_zone", "weight_slab_min_g", "weight_slab_max_g",
                       "price_slab_min", "price_slab_max"],
                columns="marketplace",
                values="fee_value",
                aggfunc="mean",
            ).reset_index()

            st.write(f"**{len(pivot)} rows** of {fee_type} compared across marketplaces.")
            st.dataframe(pivot, use_container_width=True, hide_index=True)

            st.download_button(
                "Download comparison as CSV",
                data=pivot.to_csv(index=False).encode("utf-8"),
                file_name=f"benchmark_{fee_type}.csv",
                mime="text/csv",
            )
