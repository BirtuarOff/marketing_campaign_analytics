"""Unit tests for the core pipeline components.

Run with:  pytest -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_sample_data import generate  # noqa: E402
from src.config import load_config  # noqa: E402
from src.data_cleaning import add_rfm_segments, clean_data  # noqa: E402
from src.database import Database, iter_named_queries  # noqa: E402
from src.utils import format_currency, format_pct, validate_columns  # noqa: E402

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


@pytest.fixture(scope="module")
def cfg():
    """Project configuration fixture."""
    return load_config()


@pytest.fixture(scope="module")
def raw_df() -> pd.DataFrame:
    """Small synthetic raw dataset."""
    return generate(rows=300, seed=7)


@pytest.fixture(scope="module")
def clean_df(raw_df: pd.DataFrame, cfg) -> pd.DataFrame:
    """Cleaned + RFM-segmented dataset."""
    return add_rfm_segments(clean_data(raw_df, cfg), cfg.rfm_segments)


def test_cleaning_removes_missing_income(clean_df: pd.DataFrame) -> None:
    assert clean_df["Income"].isna().sum() == 0


def test_cleaning_removes_age_outliers(clean_df: pd.DataFrame, cfg) -> None:
    assert clean_df["Age"].max() <= cfg.max_customer_age


def test_derived_features_exist(clean_df: pd.DataFrame) -> None:
    for col in ("TotalSpend", "TotalPurchases", "AvgOrderValue", "RFM_Segment"):
        assert col in clean_df.columns


def test_total_spend_is_sum_of_categories(clean_df: pd.DataFrame) -> None:
    spend_cols = [
        "MntWines", "MntFruits", "MntMeatProducts",
        "MntFishProducts", "MntSweetProducts", "MntGoldProds",
    ]
    assert (clean_df[spend_cols].sum(axis=1) == clean_df["TotalSpend"]).all()


def test_rfm_scores_in_range(clean_df: pd.DataFrame, cfg) -> None:
    for col in ("R_Score", "F_Score", "M_Score"):
        assert clean_df[col].between(1, cfg.rfm_segments).all()


def test_database_roundtrip_and_kpis(clean_df: pd.DataFrame, tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    db.load_dataframe(clean_df, "customers")
    db.execute_script(SQL_DIR / "create_views.sql")

    for name, query in iter_named_queries(SQL_DIR / "kpi_queries.sql"):
        result = db.run_query(query)
        assert not result.empty, f"KPI query '{name}' returned no rows"


def test_validate_columns_raises() -> None:
    df = pd.DataFrame({"A": [1]})
    with pytest.raises(ValueError, match="missing required columns"):
        validate_columns(df, ["A", "B"])


def test_formatters() -> None:
    assert format_currency(1234.5) == "$1,234.50"
    assert format_pct(0.153) == "15.3%"
    assert format_pct(15.3) == "15.3%"
