"""Generate a realistic synthetic sample of the marketing campaign dataset.

Useful for testing the pipeline end-to-end before downloading the real
Kaggle dataset. The synthetic data matches the schema and rough statistical
shape of the original iFood / Customer Personality Analysis file.

Usage:
    python scripts/generate_sample_data.py [--rows 2240] [--seed 42]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Allow running as a standalone script from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_config  # noqa: E402
from src.logger import get_logger, setup_logging  # noqa: E402
from src.utils import ensure_dir  # noqa: E402


def generate(rows: int, seed: int) -> pd.DataFrame:
    """Create a synthetic marketing campaign dataset.

    Args:
        rows: Number of customer rows to generate.
        seed: Random seed for reproducibility.

    Returns:
        DataFrame matching the Kaggle schema.
    """
    rng = np.random.default_rng(seed)

    income = np.clip(rng.lognormal(mean=10.8, sigma=0.45, size=rows), 3000, 170000)
    engagement = np.clip((income - income.min()) / (income.max() - income.min()), 0.02, 1)

    def spend(scale: float) -> np.ndarray:
        return (rng.gamma(1.6, scale, rows) * engagement).astype(int)

    df = pd.DataFrame(
        {
            "ID": np.arange(1, rows + 1),
            "Year_Birth": rng.integers(1940, 1998, rows),
            "Education": rng.choice(
                ["Graduation", "PhD", "Master", "2n Cycle", "Basic"],
                rows,
                p=[0.50, 0.22, 0.16, 0.09, 0.03],
            ),
            "Marital_Status": rng.choice(
                ["Married", "Together", "Single", "Divorced", "Widow", "Alone", "YOLO"],
                rows,
                p=[0.38, 0.26, 0.21, 0.10, 0.03, 0.01, 0.01],
            ),
            "Income": np.round(income, 1),
            "Kidhome": rng.choice([0, 1, 2], rows, p=[0.58, 0.38, 0.04]),
            "Teenhome": rng.choice([0, 1, 2], rows, p=[0.52, 0.44, 0.04]),
            "Dt_Customer": pd.to_datetime("2012-07-30")
            + pd.to_timedelta(rng.integers(0, 720, rows), unit="D"),
            "Recency": rng.integers(0, 100, rows),
            "MntWines": spend(190),
            "MntFruits": spend(17),
            "MntMeatProducts": spend(105),
            "MntFishProducts": spend(24),
            "MntSweetProducts": spend(17),
            "MntGoldProds": spend(28),
            "NumDealsPurchases": rng.poisson(2.3, rows),
            "NumWebPurchases": rng.poisson(4.1, rows),
            "NumCatalogPurchases": (rng.poisson(2.7, rows) * engagement * 2).astype(int),
            "NumStorePurchases": rng.poisson(5.8, rows),
            "NumWebVisitsMonth": rng.integers(0, 14, rows),
            "Complain": rng.choice([0, 1], rows, p=[0.99, 0.01]),
            "Z_CostContact": 3,
            "Z_Revenue": 11,
        }
    )

    # Campaign acceptance correlates with engagement (higher spenders respond more).
    for i, base in zip(range(1, 6), (0.06, 0.013, 0.07, 0.07, 0.07)):
        prob = np.clip(base + engagement * 0.10, 0, 0.55)
        df[f"AcceptedCmp{i}"] = rng.binomial(1, prob)
    df["Response"] = rng.binomial(1, np.clip(0.08 + engagement * 0.14, 0, 0.6))

    # Inject realistic imperfections found in the original data.
    missing_idx = rng.choice(rows, size=max(1, rows // 90), replace=False)
    df.loc[missing_idx, "Income"] = np.nan
    if rows >= 50:
        df.loc[rng.choice(rows, 2, replace=False), "Year_Birth"] = [1893, 1899]

    df["Dt_Customer"] = df["Dt_Customer"].dt.strftime("%d-%m-%Y")
    return df


def main() -> int:
    """Generate the sample file at the configured raw-data path."""
    parser = argparse.ArgumentParser(description="Generate synthetic sample data.")
    parser.add_argument("--rows", type=int, default=2240, help="Number of rows.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    args = parser.parse_args()

    cfg = load_config()
    setup_logging(cfg.log_level, cfg.log_file, cfg.log_format)
    logger = get_logger("sample_data")

    df = generate(args.rows, args.seed)
    ensure_dir(cfg.raw_data_path.parent)
    df.to_csv(cfg.raw_data_path, sep=cfg.separator, index=False)
    logger.info("Sample dataset written: %s (%d rows)", cfg.raw_data_path, len(df))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
