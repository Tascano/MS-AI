"""Normalized long-form schema for marketplace seller fees.

One row = one (marketplace, category, fee_type, slab) cell. Everything else
(comparisons, pivots, dashboards) is built downstream from this single tidy
table so adding a new marketplace never requires reshaping existing rows.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Marketplace = Literal["flipkart", "amazon", "meesho", "myntra", "ajio"]

FeeType = Literal[
    "commission",
    "fixed_fee",
    "collection_fee",
    "shipping_forward",
    "shipping_reverse",
    "rto",
    "pick_and_pack",
    "storage",
    "fassured",
    "gst_on_fee",
    "other",
]

FeeUnit = Literal[
    "pct",            # percent of order item value
    "inr",            # absolute INR per order
    "inr_per_500g",   # weight-slab shipping
    "inr_per_kg",
    "inr_per_unit",
    "inr_per_day",    # storage
]

PaymentMode = Literal["prepaid", "cod", "any"]
ShippingZone = Literal["local", "zonal", "national", "any"]


class FeeRow(BaseModel):
    """A single fee data point at the most granular level the source exposes."""

    marketplace: Marketplace
    snapshot_date: date

    # Category hierarchy. category_path holds full breadcrumbs (top → leaf);
    # leaf_category duplicates the last element for convenient filtering.
    vertical: str | None = None
    category_path: list[str] = Field(default_factory=list)
    leaf_category: str

    fee_type: FeeType
    fee_subtype: str | None = None  # e.g. "FBF" vs "non-FBF", "premium" vs "standard"
    payment_mode: PaymentMode = "any"
    shipping_zone: ShippingZone = "any"

    # Slab boundaries — None on either side means open-ended.
    price_slab_min: float | None = None
    price_slab_max: float | None = None
    weight_slab_min_g: int | None = None
    weight_slab_max_g: int | None = None

    fee_value: float
    fee_unit: FeeUnit
    gst_inclusive: bool | None = None

    # Provenance — keep a pointer to the raw artifact so any row can be re-derived.
    raw_source_url: str | None = None
    raw_source_path: str | None = None
    notes: str | None = None

    @field_validator("category_path")
    @classmethod
    def _strip_path(cls, v: list[str]) -> list[str]:
        return [p.strip() for p in v if p and p.strip()]

    @field_validator("leaf_category")
    @classmethod
    def _strip_leaf(cls, v: str) -> str:
        return v.strip()


class CrawlManifest(BaseModel):
    """Index of raw payloads captured in a single crawl session."""

    marketplace: Marketplace
    started_at: str
    finished_at: str | None = None
    pages_visited: list[str] = Field(default_factory=list)
    artifacts: list[str] = Field(default_factory=list)
    notes: str | None = None
