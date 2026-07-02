"""Data cleaning and feature engineering.

Transforms the raw marketing campaign dataset into an analysis-ready table:
missing-value handling, outlier removal, type coercion and derived business
features (total spend, age, tenure, RFM inputs, etc.).
"""

from __future__ import annotations

import pandas as pd

from src.config import Config
from src.logger import get_logger
from src.utils import timeit

logger = get_logger(__name__)

SPEND_COLUMNS: list[str] = [
    "MntWines",
    "MntFruits",
    "MntMeatProducts",
    "MntFishProducts",
    "MntSweetProducts",
    "MntGoldProds",
]

PURCHASE_COLUMNS: list[str] = [
    "NumWebPurchases",
    "NumCatalogPurchases",
    "NumStorePurchases",
]

CAMPAIGN_COLUMNS: list[str] = [
    "AcceptedCmp1",
    "AcceptedCmp2",
    "AcceptedCmp3",
    "AcceptedCmp4",
    "AcceptedCmp5",
]

# Non-standard marital statuses in the raw data are consolidated.
MARITAL_STATUS_MAP: dict[str, str] = {
    "Married": "Married",
    "Together": "Together",
    "Single": "Single",
    "Divorced": "Divorced",
    "Widow": "Widow",
    "Alone": "Single",
    "Absurd": "Single",
    "YOLO": "Single",
}


def _handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Impute missing income with the median grouped by education level."""
    n_missing = int(df["Income"].isna().sum())
    if n_missing:
        df["Income"] = df.groupby("Education")["Income"].transform(
            lambda s: s.fillna(s.median())
        )
        df["Income"] = df["Income"].fillna(df["Income"].median())
        logger.info("Imputed %d missing Income values (education-level median)", n_missing)
    return df


def _remove_outliers(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Drop implausible ages and extreme income outliers."""
    before = len(df)
    df = df[df["Age"] <= cfg.max_customer_age]
    df = df[df["Income"] <= cfg.max_income]
    removed = before - len(df)
    if removed:
        logger.info("Removed %d outlier rows (age/income bounds)", removed)
    return df


@timeit
def clean_data(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Run the full cleaning and feature-engineering pipeline.

    Args:
        df: Raw dataset from :func:`src.data_loader.load_raw_data`.
        cfg: Project configuration.

    Returns:
        Cleaned, analysis-ready DataFrame.
    """
    df = df.copy()

    # --- basic hygiene -------------------------------------------------
    df = df.drop_duplicates(subset="ID")
    df = df.drop(columns=[c for c in ("Z_CostContact", "Z_Revenue") if c in df.columns])
    df["Marital_Status"] = df["Marital_Status"].map(MARITAL_STATUS_MAP).fillna("Other")
    df["Dt_Customer"] = pd.to_datetime(df["Dt_Customer"], format="mixed", dayfirst=True)

    df = _handle_missing_values(df)

    # --- derived features ----------------------------------------------
    df["Age"] = cfg.reference_year - df["Year_Birth"]
    df["Children"] = df["Kidhome"] + df["Teenhome"]
    df["TotalSpend"] = df[SPEND_COLUMNS].sum(axis=1)
    df["TotalPurchases"] = df[PURCHASE_COLUMNS].sum(axis=1)
    df["TotalAcceptedCmp"] = df[CAMPAIGN_COLUMNS].sum(axis=1)
    df["AcceptedAnyCmp"] = (df["TotalAcceptedCmp"] > 0).astype(int)

    reference_date = df["Dt_Customer"].max()
    df["TenureDays"] = (reference_date - df["Dt_Customer"]).dt.days
    df["AvgOrderValue"] = (
        df["TotalSpend"] / df["TotalPurchases"].replace(0, pd.NA)
    ).fillna(0.0).round(2)

    df["AgeGroup"] = pd.cut(
        df["Age"],
        bins=[0, 30, 40, 50, 60, 120],
        labels=["<30", "30-39", "40-49", "50-59", "60+"],
    ).astype(str)

    df["IncomeSegment"] = pd.qcut(
        df["Income"], q=4, labels=["Low", "Lower-Mid", "Upper-Mid", "High"]
    ).astype(str)

    df = _remove_outliers(df, cfg)

    # store dates as ISO strings for clean SQLite round-tripping
    df["Dt_Customer"] = df["Dt_Customer"].dt.strftime("%Y-%m-%d")

    logger.info("Cleaned dataset: %d rows x %d columns", *df.shape)
    return df.reset_index(drop=True)


def add_rfm_segments(df: pd.DataFrame, n_segments: int = 4) -> pd.DataFrame:
    """Score customers on Recency, Frequency and Monetary value.

    Each dimension is scored 1..n_segments using quantiles, then combined
    into a named business segment.

    Args:
        df: Cleaned dataset containing Recency, TotalPurchases, TotalSpend.
        n_segments: Number of quantile buckets per RFM dimension.

    Returns:
        DataFrame with R/F/M scores, RFM_Score and RFM_Segment columns.
    """
    df = df.copy()
    labels_asc = list(range(1, n_segments + 1))
    labels_desc = labels_asc[::-1]

    df["R_Score"] = pd.qcut(df["Recency"], q=n_segments, labels=labels_desc).astype(int)
    df["F_Score"] = pd.qcut(
        df["TotalPurchases"].rank(method="first"), q=n_segments, labels=labels_asc
    ).astype(int)
    df["M_Score"] = pd.qcut(
        df["TotalSpend"].rank(method="first"), q=n_segments, labels=labels_asc
    ).astype(int)

    df["RFM_Score"] = df["R_Score"] + df["F_Score"] + df["M_Score"]

    def _segment(score: int) -> str:
        if score >= 10:
            return "Champions"
        if score >= 8:
            return "Loyal Customers"
        if score >= 6:
            return "Potential Loyalists"
        if score >= 4:
            return "At Risk"
        return "Hibernating"

    df["RFM_Segment"] = df["RFM_Score"].apply(_segment)
    logger.info(
        "RFM segmentation complete: %s",
        df["RFM_Segment"].value_counts().to_dict(),
    )
    return df
