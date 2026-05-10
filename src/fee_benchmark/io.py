"""Read/write the normalized fee dataset."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schema import FeeRow


def rows_to_df(rows: list[FeeRow]) -> pd.DataFrame:
    return pd.DataFrame([r.model_dump() for r in rows])


def write_dataset(rows: list[FeeRow], out_dir: Path, stem: str) -> dict[str, Path]:
    """Write the dataset as CSV + Parquet + Excel. Returns the paths written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    df = rows_to_df(rows)

    csv_path = out_dir / f"{stem}.csv"
    pq_path = out_dir / f"{stem}.parquet"
    xlsx_path = out_dir / f"{stem}.xlsx"

    df.to_csv(csv_path, index=False)
    df.to_parquet(pq_path, index=False)

    # Excel: one sheet per fee_type for easier eyeballing by stakeholders.
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="all_fees", index=False)
        if not df.empty:
            for fee_type, sub in df.groupby("fee_type"):
                sheet = str(fee_type)[:31] or "other"
                sub.to_excel(xw, sheet_name=sheet, index=False)

    return {"csv": csv_path, "parquet": pq_path, "xlsx": xlsx_path}


def read_dataset(path: Path) -> pd.DataFrame:
    suf = path.suffix.lower()
    if suf == ".parquet":
        return pd.read_parquet(path)
    if suf == ".csv":
        return pd.read_csv(path)
    if suf in (".xlsx", ".xls"):
        return pd.read_excel(path, sheet_name="all_fees")
    raise ValueError(f"Unsupported dataset format: {suf}")
