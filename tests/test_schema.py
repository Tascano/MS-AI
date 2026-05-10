from datetime import date

import pytest
from pydantic import ValidationError

from fee_benchmark.io import rows_to_df
from fee_benchmark.schema import FeeRow


def test_minimal_row_validates():
    row = FeeRow(
        marketplace="flipkart",
        snapshot_date=date(2026, 5, 10),
        leaf_category="Smartphones",
        category_path=["Electronics", "Mobiles", "Smartphones"],
        fee_type="commission",
        fee_value=8.5,
        fee_unit="pct",
    )
    assert row.leaf_category == "Smartphones"
    assert row.category_path[0] == "Electronics"


def test_unknown_fee_type_rejected():
    with pytest.raises(ValidationError):
        FeeRow(
            marketplace="flipkart",
            snapshot_date=date(2026, 5, 10),
            leaf_category="X",
            fee_type="not_a_real_fee_type",  # type: ignore[arg-type]
            fee_value=1.0,
            fee_unit="inr",
        )


def test_rows_to_df_roundtrips_columns():
    rows = [
        FeeRow(
            marketplace="flipkart",
            snapshot_date=date(2026, 5, 10),
            leaf_category="Smartphones",
            fee_type="shipping_forward",
            fee_subtype="local first 500g",
            shipping_zone="local",
            weight_slab_min_g=0,
            weight_slab_max_g=500,
            fee_value=35.0,
            fee_unit="inr",
        )
    ]
    df = rows_to_df(rows)
    assert {"marketplace", "fee_type", "fee_value", "fee_unit"} <= set(df.columns)
    assert df.loc[0, "weight_slab_max_g"] == 500
