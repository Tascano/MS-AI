"""Command-line entrypoint: `fb crawl|parse|export|benchmark ...`."""

from __future__ import annotations

import asyncio
import os
from datetime import date
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console

from . import io as fb_io

load_dotenv()
console = Console()
app = typer.Typer(no_args_is_help=True, add_completion=False)
crawl_app = typer.Typer(no_args_is_help=True)
parse_app = typer.Typer(no_args_is_help=True)
app.add_typer(crawl_app, name="crawl", help="Capture rate-card payloads from a marketplace.")
app.add_typer(parse_app, name="parse", help="Turn raw captures into normalized fee rows.")


def _user_data_dir(marketplace: str) -> Path:
    base = Path(os.getenv("PLAYWRIGHT_USER_DATA_DIR", ".playwright"))
    return base / marketplace


def _data_root() -> Path:
    return Path(os.getenv("DATA_ROOT", "data"))


# ---------- crawl ----------

@crawl_app.command("flipkart")
def crawl_flipkart(
    start_url: str = typer.Option(
        "https://seller.flipkart.com/", help="Where to land in the seller portal."
    ),
    walk: bool = typer.Option(False, help="Programmatic category walk (requires selectors)."),
    rate_card_url: str | None = typer.Option(
        None, help="Direct URL to the Rate Card page (used when --walk is set)."
    ),
) -> None:
    from .crawlers import flipkart

    output_root = _data_root() / "raw"
    udd = _user_data_dir("flipkart")
    if walk:
        if not rate_card_url:
            raise typer.BadParameter("--rate-card-url is required with --walk")
        run_dir = asyncio.run(flipkart.walk(udd, output_root, rate_card_url))
    else:
        run_dir = asyncio.run(flipkart.shadow(udd, output_root, start_url))
    console.print(f"[green]Captured run:[/green] {run_dir}")


@crawl_app.command("amazon")
def crawl_amazon(start_url: str = "https://sellercentral.amazon.in/") -> None:
    from .crawlers import amazon

    run_dir = asyncio.run(amazon.shadow(_user_data_dir("amazon"), _data_root() / "raw", start_url))
    console.print(f"[green]Captured run:[/green] {run_dir}")


@crawl_app.command("meesho")
def crawl_meesho(start_url: str = "https://supplier.meesho.com/") -> None:
    from .crawlers import meesho

    run_dir = asyncio.run(meesho.shadow(_user_data_dir("meesho"), _data_root() / "raw", start_url))
    console.print(f"[green]Captured run:[/green] {run_dir}")


# ---------- parse ----------

@parse_app.command("flipkart")
def parse_flipkart(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
    snapshot_date: str | None = typer.Option(None, help="YYYY-MM-DD, default = today."),
    out: Path = typer.Option(Path("data/processed"), help="Output directory."),
    stem: str = typer.Option("flipkart_fees", help="Filename stem (no extension)."),
) -> None:
    from .parsers import flipkart as fk_parser

    snap = date.fromisoformat(snapshot_date) if snapshot_date else date.today()
    rows = fk_parser.parse_run(run_dir, snapshot=snap)
    if not rows:
        console.print("[yellow]No fee rows extracted. Inspect _index.jsonl and tighten the parser.[/yellow]")
    paths = fb_io.write_dataset(rows, out, stem)
    console.print(f"[green]Wrote {len(rows)} rows[/green] → {', '.join(str(p) for p in paths.values())}")


# ---------- benchmark ----------

@app.command("benchmark")
def benchmark(
    inputs: list[Path] = typer.Argument(..., help="Processed dataset files (CSV/Parquet/XLSX)."),
    out: Path = typer.Option(Path("data/processed/benchmark.xlsx"), help="Excel comparison file."),
) -> None:
    """Concatenate per-marketplace datasets and emit a side-by-side comparison."""
    import pandas as pd

    frames = [fb_io.read_dataset(p) for p in inputs]
    df = pd.concat(frames, ignore_index=True)

    pivot = (
        df.assign(_key=df["category_path"].apply(lambda p: " > ".join(p) if isinstance(p, list) else str(p)))
        .pivot_table(
            index=["_key", "fee_type", "fee_subtype", "fee_unit"],
            columns="marketplace",
            values="fee_value",
            aggfunc="mean",
        )
        .reset_index()
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="long", index=False)
        pivot.to_excel(xw, sheet_name="comparison", index=False)
    console.print(f"[green]Wrote benchmark[/green] → {out}")


if __name__ == "__main__":
    app()
