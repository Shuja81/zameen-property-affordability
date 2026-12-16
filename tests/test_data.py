"""Data-quality tests for the cleaned table. Run: python tests/test_data.py  (or pytest)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
d = pd.read_csv(ROOT / "data/clean/zameen_clean.csv", low_memory=False)


def test_scope():
    assert set(d.city) == {"Islamabad", "Karachi", "Lahore", "Peshawar"}
    assert set(d.snapshot_year) == {2019, 2022}
    assert set(d.property_type) == {"House"}
    assert set(d.purpose) == {"For Sale", "For Rent"}


def test_keys_unique():
    assert not d.duplicated(["snapshot_year", "property_id"]).any()


def test_values_positive():
    assert (d.price > 0).all() and (d.area_marla > 0).all() and (d.price_per_marla > 0).all()


def test_no_fake_zeros():
    assert not (d.bedrooms == 0).any() and not (d.baths == 0).any()
    assert d.agency.notna().all()


def test_price_per_marla_consistent():
    assert ((d.price / d.area_marla - d.price_per_marla).abs() / d.price_per_marla < 1e-6).all()


def test_nearby_only_2022():
    assert d[d.snapshot_year == 2019].nearby_schools.isna().all()


def test_cpi_attached():
    assert d.cpi.notna().all() and (d.price_per_marla_real > 0).all()


def test_coordinates_in_pakistan():
    c = d.dropna(subset=["latitude", "longitude"])
    share = (c.latitude.between(23, 37.5) & c.longitude.between(60, 78)).mean()
    assert share > 0.99, share


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn(); print("PASS", name)
            except AssertionError as e:
                failed += 1; print("FAIL", name, e)
    raise SystemExit(failed)
