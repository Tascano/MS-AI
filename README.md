# Marketplace Fee Benchmarking

Toolkit for collecting, normalizing, and comparing seller fees across Indian
marketplaces (Flipkart first; Amazon and Meesho stubs in place).

> **New here? Don't know Python?** Read
> **[GETTING_STARTED_WINDOWS.md](GETTING_STARTED_WINDOWS.md)** instead — it
> walks you through everything (install Python, double-click `setup.bat`,
> double-click `run.bat`, use the web UI). The rest of this README is for
> developers / advanced users who prefer the command line.

## Before you run anything — read this

Automated access to seller portals (Flipkart Seller Hub, Amazon Seller
Central, Meesho Supplier Panel) is restricted by each platform's Terms of
Service. **Run this only against an account you own or are authorized to
operate**, ideally with the platform's awareness or under a benchmarking
arrangement. Prefer official downloads / API access where available:

  * Flipkart publishes a [Rate Card PDF](https://seller.flipkart.com/) per
    category inside the seller portal — download that directly when you can.
  * Amazon Seller Central exposes the [Selling Partner API](https://developer-docs.amazon.com/sp-api/),
    which is the supported path for fee data.
  * Meesho's supplier docs are available inside the supplier panel.

The crawler in this repo is built around a *persistent, human-driven* login
session, not a credential-stuffing flow — you log in (and solve OTP) yourself
in a real Chromium window the first time, and Playwright reuses that profile
on subsequent runs. No credentials are ever stored in this repo.

## Architecture

```
┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
│  crawl (capture) │ ───► │  parse (extract) │ ───► │  benchmark       │
│  Playwright +    │      │  JSON → FeeRow   │      │  cross-MP pivots │
│  XHR sniffing    │      │  (pydantic)      │      │  CSV/Parquet/XLSX│
└──────────────────┘      └──────────────────┘      └──────────────────┘
   data/raw/<mp>/...         data/processed/             notebooks/
```

Capture and parse are decoupled: every JSON the portal returns is dumped to
`data/raw/<marketplace>/<run_id>/`, and the parser is run offline against
those files. When the parser misses something, you fix it and re-run without
touching the portal.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium
cp .env.example .env       # edit if you want to override paths
```

## Two ways to use it

### A. Streamlit web UI (easiest)

```bash
streamlit run streamlit_app.py
```

Opens a browser tab with four pages: **Capture → Parse → View → Benchmark**.
Same pipeline as the CLI, just point-and-click. See
[GETTING_STARTED_WINDOWS.md](GETTING_STARTED_WINDOWS.md) for a non-technical
walkthrough including Python installation, double-clickable `setup.bat` /
`run.bat` launchers, and a section on how the (lack of) login storage works.

### B. CLI

## CLI usage

### 1. Capture Flipkart rate cards (shadow mode — recommended first run)

```bash
fb crawl flipkart
```

This opens a real Chromium window. Steps:

  1. Log into `seller.flipkart.com` (handle OTP yourself).
  2. Navigate to **Growth → Rate Card** (path may vary by account).
  3. Click through every category / subcategory you want benchmarked.
  4. Close the window when done.

Every JSON XHR from `seller.flipkart.com` / `sellerapi.flipkart.com` is
written to `data/raw/flipkart/<run_id>/*.json` along with an `_index.jsonl`
mapping filenames back to URLs.

### 2. Tighten the capture filter (optional, after the first run)

Open `_index.jsonl` and identify the endpoint(s) that actually return rate
data (vs. analytics, telemetry, etc.). Then in
`src/fee_benchmark/crawlers/flipkart.py` set:

```python
RATE_CARD_API_PATTERN = re.compile(r"/rate-?card|/fee-?config")
```

Subsequent runs will skip non-relevant payloads.

### 3. Parse → normalized dataset

```bash
fb parse flipkart data/raw/flipkart/<run_id>
# Writes data/processed/flipkart_fees.{csv,parquet,xlsx}
```

The Excel file has one sheet per `fee_type` for stakeholder-friendly
browsing. The CSV/Parquet are the canonical artifacts for analysis.

### 4. (Optional) Programmatic category walk

After you've inspected the live Rate Card page once and identified the
dropdown selectors, fill them into `CATEGORY_NAV_SELECTORS` in
`crawlers/flipkart.py` and run:

```bash
fb crawl flipkart --walk --rate-card-url "<paste rate card URL>"
```

### 5. Add Amazon / Meesho

The same shadow-mode capture works for `fb crawl amazon` and
`fb crawl meesho`. Parsers for those marketplaces are not yet implemented —
add `parsers/amazon.py` and `parsers/meesho.py` following the Flipkart
template once you have raw captures to inspect.

### 6. Benchmark

```bash
fb benchmark data/processed/flipkart_fees.parquet \
             data/processed/amazon_fees.parquet \
             data/processed/meesho_fees.parquet \
             --out data/processed/benchmark.xlsx
```

Or open `notebooks/benchmark.py` as a Jupytext notebook for interactive
exploration (commission deltas, shipping-by-zone pivots, "where is Flipkart
materially more expensive than peers", etc.).

## Schema

One tidy long-form table covers every fee at the most granular level:

| field | example |
|---|---|
| `marketplace` | `flipkart` |
| `snapshot_date` | `2026-05-10` |
| `category_path` | `["Electronics", "Mobiles", "Smartphones"]` |
| `leaf_category` | `Smartphones` |
| `fee_type` | `commission` / `shipping_forward` / `rto` / … |
| `fee_subtype` | `local first 500g` |
| `payment_mode` | `prepaid` / `cod` / `any` |
| `shipping_zone` | `local` / `zonal` / `national` / `any` |
| `price_slab_min/max` | `0` / `500` |
| `weight_slab_min_g/max_g` | `0` / `500` |
| `fee_value`, `fee_unit` | `35.0`, `inr` |
| `raw_source_url`, `raw_source_path` | provenance pointer |

Full enum lists live in `src/fee_benchmark/schema.py`.

## Tests

```bash
pytest
```

## What's intentionally NOT here

  * **Hard-coded selectors / endpoints for the live portal.** They drift —
    keeping the crawler's filter loose by default and letting parsers bear
    the burden makes the toolkit survive UI redesigns.
  * **A scripted login flow.** Persistent context + manual login is both
    safer and more ToS-friendly than automating credential entry.
  * **PDF rate-card parsing.** If Flipkart gives you a PDF, parsing it with
    `pdfplumber` is straightforward — add `parsers/flipkart_pdf.py` and feed
    rows into the same `FeeRow` schema.
