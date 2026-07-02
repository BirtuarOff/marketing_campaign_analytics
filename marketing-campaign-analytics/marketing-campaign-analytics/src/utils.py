"""Reusable utility helpers shared across the pipeline."""

from __future__ import annotations

import functools
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

import pandas as pd

from src.logger import get_logger

logger = get_logger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def ensure_dir(path: Path | str) -> Path:
    """Create a directory (and parents) if it does not exist.

    Args:
        path: Directory path to create.

    Returns:
        The path as a :class:`pathlib.Path` object.
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def timeit(func: F) -> F:
    """Decorator that logs the execution time of a function."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        logger.info("%s completed in %.2fs", func.__name__, elapsed)
        return result

    return wrapper  # type: ignore[return-value]


def save_dataframe(df: pd.DataFrame, path: Path | str, index: bool = False) -> Path:
    """Persist a DataFrame to CSV, creating parent directories as needed.

    Args:
        df: DataFrame to save.
        path: Destination CSV path.
        index: Whether to write the index column.

    Returns:
        The path the file was written to.
    """
    path = Path(path)
    ensure_dir(path.parent)
    df.to_csv(path, index=index)
    logger.info("Saved %d rows to %s", len(df), path)
    return path


def format_currency(value: float, symbol: str = "$") -> str:
    """Format a numeric value as a human-readable currency string.

    Args:
        value: Numeric amount.
        symbol: Currency symbol prefix.

    Returns:
        Formatted string, e.g. ``$1,234.50``.
    """
    return f"{symbol}{value:,.2f}"


def format_pct(value: float, decimals: int = 1) -> str:
    """Format a ratio (0-1) or percentage value as ``xx.x%``.

    Values <= 1 are assumed to be ratios and multiplied by 100.

    Args:
        value: Ratio or percentage.
        decimals: Number of decimal places.

    Returns:
        Formatted percentage string.
    """
    pct = value * 100 if abs(value) <= 1 else value
    return f"{pct:.{decimals}f}%"


def validate_columns(df: pd.DataFrame, required: list[str]) -> None:
    """Raise a descriptive error if required columns are missing.

    Args:
        df: DataFrame to validate.
        required: Column names that must be present.

    Raises:
        ValueError: If any required column is absent.
    """
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(
            f"Dataset is missing required columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )
