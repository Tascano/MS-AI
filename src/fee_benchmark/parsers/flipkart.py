"""Parse Flipkart rate-card JSON captures into normalized FeeRow records.

Flipkart's seller-portal rate-card payload shape isn't publicly documented,
and it changes — so this parser is intentionally tolerant: it walks any nested
dict/list, looks for fee-shaped objects, and emits one FeeRow per slab. After
a real capture run, inspect data/raw/flipkart/<run_id>/_index.jsonl to find
the relevant endpoint(s), then sharpen `EXTRACTORS` below for that exact shape.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

from ..schema import FeeRow, FeeType, FeeUnit

# Heuristic mapping from Flipkart's labels → our canonical fee_type. Extend as
# new labels are observed in raw captures.
_FEE_LABEL_TO_TYPE: dict[str, FeeType] = {
    "commission": "commission",
    "marketplace fee": "commission",
    "fixed fee": "fixed_fee",
    "collection fee": "collection_fee",
    "payment collection": "collection_fee",
    "shipping fee": "shipping_forward",
    "forward shipping": "shipping_forward",
    "reverse shipping": "shipping_reverse",
    "return shipping": "shipping_reverse",
    "rto": "rto",
    "pick and pack": "pick_and_pack",
    "pick & pack": "pick_and_pack",
    "storage": "storage",
    "fassured": "fassured",
    "gst": "gst_on_fee",
}

_PCT_HINT = re.compile(r"(percent|pct|%|rate)", re.IGNORECASE)
_INR_HINT = re.compile(r"(inr|amount|value|fee)", re.IGNORECASE)
_PER_500G = re.compile(r"500\s*g", re.IGNORECASE)
_PER_KG = re.compile(r"per\s*kg|/\s*kg", re.IGNORECASE)


def _classify_fee_type(label: str) -> FeeType:
    s = (label or "").lower()
    for key, ft in _FEE_LABEL_TO_TYPE.items():
        if key in s:
            return ft
    return "other"


def _classify_fee_unit(label: str, value: float) -> FeeUnit:
    s = (label or "").lower()
    if _PER_500G.search(s):
        return "inr_per_500g"
    if _PER_KG.search(s):
        return "inr_per_kg"
    if "%" in s or _PCT_HINT.search(s):
        return "pct"
    if 0 < value < 1 and not _INR_HINT.search(s):
        # Fractional values without an INR hint — assume rate.
        return "pct"
    return "inr"


def _walk(obj: Any, path: list[str] | None = None) -> Iterator[tuple[list[str], dict[str, Any]]]:
    """Yield every dict in `obj` along with the key-path that reached it."""
    path = path or []
    if isinstance(obj, dict):
        yield path, obj
        for k, v in obj.items():
            yield from _walk(v, path + [str(k)])
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, path + [f"[{i}]"])


def _extract_category_path(blob: dict[str, Any]) -> list[str]:
    for key in ("categoryPath", "category_path", "breadcrumbs", "categoryHierarchy"):
        v = blob.get(key)
        if isinstance(v, list) and all(isinstance(x, str) for x in v):
            return list(v)
        if isinstance(v, str) and ">" in v:
            return [p.strip() for p in v.split(">") if p.strip()]
    # Single-field fallbacks
    for key in ("category", "vertical", "subCategory", "leafCategory"):
        v = blob.get(key)
        if isinstance(v, str):
            return [v]
    return []


def _row_from_node(
    blob: dict[str, Any],
    *,
    snapshot: date,
    source_url: str | None,
    source_path: str,
) -> FeeRow | None:
    """Try to coerce a candidate dict node into a FeeRow."""
    # A "fee-shaped" node has at minimum: a label/name and a numeric value.
    label = (
        blob.get("feeName")
        or blob.get("name")
        or blob.get("label")
        or blob.get("type")
        or blob.get("feeType")
    )
    value = (
        blob.get("value")
        or blob.get("rate")
        or blob.get("amount")
        or blob.get("fee")
        or blob.get("percentage")
    )
    if not isinstance(label, str) or not isinstance(value, (int, float)):
        return None

    cat_path = _extract_category_path(blob)
    if not cat_path:
        return None

    fee_type = _classify_fee_type(label)
    fee_unit = _classify_fee_unit(label, float(value))

    return FeeRow(
        marketplace="flipkart",
        snapshot_date=snapshot,
        category_path=cat_path,
        leaf_category=cat_path[-1],
        fee_type=fee_type,
        fee_subtype=label,
        price_slab_min=_num(blob.get("priceMin") or blob.get("minPrice") or blob.get("slabMin")),
        price_slab_max=_num(blob.get("priceMax") or blob.get("maxPrice") or blob.get("slabMax")),
        weight_slab_min_g=_num_int(blob.get("weightMinG") or blob.get("minWeightG")),
        weight_slab_max_g=_num_int(blob.get("weightMaxG") or blob.get("maxWeightG")),
        fee_value=float(value),
        fee_unit=fee_unit,
        raw_source_url=source_url,
        raw_source_path=source_path,
    )


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) else None


def _num_int(v: Any) -> int | None:
    return int(v) if isinstance(v, (int, float)) else None


def parse_run(run_dir: Path, snapshot: date | None = None) -> list[FeeRow]:
    """Parse every JSON capture in a crawl run directory."""
    snapshot = snapshot or date.today()
    rows: list[FeeRow] = []

    index = run_dir / "_index.jsonl"
    url_by_file: dict[str, str] = {}
    if index.exists():
        for line in index.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
                url_by_file[rec["file"]] = rec["url"]
            except (json.JSONDecodeError, KeyError):
                continue

    for json_file in sorted(run_dir.glob("*.json")):
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        url = url_by_file.get(json_file.name)
        for _, node in _walk(payload):
            row = _row_from_node(
                node,
                snapshot=snapshot,
                source_url=url,
                source_path=str(json_file.relative_to(run_dir.parent.parent)),
            )
            if row is not None:
                rows.append(row)

    return rows
