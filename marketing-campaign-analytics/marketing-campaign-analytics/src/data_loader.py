"""Data ingestion layer.

Responsible only for reading the raw marketing campaign dataset from disk and
performing structural validation. All transformation logic lives in
:mod:`src.data_cleaning`.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.logger import get_logger
from src.utils import timeit, validate_columns

logger = get_logger(__name__)

REQUIRED_COLUMNS: list[str] = [
    "ID",
    "Year_Birth",
    "Education",
    "Marital_Status",
    "Income",
    "Kidhome",
    "Teenhome",
    "Dt_Customer",
    "Recency",
    "MntWines",
    "MntFruits",
    "MntMeatProducts",
    "MntFishProducts",
    "MntSweetProducts",
    "MntGoldProds",
    "NumDealsPurchases",
    "NumWebPurchases",
    "NumCatalogPurchases",
    "NumStorePurchases",
    "NumWebVisitsMonth",
    "AcceptedCmp1",
    "AcceptedCmp2",
    "AcceptedCmp3",
    "AcceptedCmp4",
    "AcceptedCmp5",
    "Complain",
    "Response",
]


@timeit
def load_raw_data(
    path: Path | str, separator: str = "\t", encoding: str = "utf-8"
) -> pd.DataFrame:
    """Load the raw marketing campaign CSV into a DataFrame.

    The loader is tolerant of both tab- and comma-separated files: if parsing
    with the configured separator yields a single column, it retries with the
    alternative separator.

    Args:
        path: Path to the raw CSV file.
        separator: Field separator ('\\t' for the original Kaggle file).
        encoding: File encoding.

    Returns:
        Raw DataFrame with validated columns.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If required columns are missing after parsing.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at '{path}'. Download "
            "'marketing_campaign.csv' from Kaggle (Customer Personality "
            "Analysis) and place it in data/raw/, or run "
            "'python scripts/generate_sample_data.py' to create sample data."
        )

    df = pd.read_csv(path, sep=separator, encoding=encoding)

    if df.shape[1] == 1:  # wrong separator, retry with the alternative
        alt = "," if separator == "\t" else "\t"
        logger.warning(
            "Parsed only one column with separator %r - retrying with %r",
            separator,
            alt,
        )
        df = pd.read_csv(path, sep=alt, encoding=encoding)

    validate_columns(df, REQUIRED_COLUMNS)
    logger.info("Loaded raw dataset: %d rows x %d columns", *df.shape)
    return df
