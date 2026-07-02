"""KPI computation layer.

All KPIs are computed in SQL (see ``sql/kpi_queries.sql``) against the SQLite
database, keeping business logic portable to any SQL warehouse. This module
orchestrates execution and exports a consolidated KPI summary.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd

from src.database import Database, iter_named_queries
from src.logger import get_logger
from src.utils import save_dataframe, timeit

logger = get_logger(__name__)

SQL_DIR: Path = Path(__file__).resolve().parents[1] / "sql"


@timeit
def compute_kpis(db: Database, sql_file: Path | str | None = None) -> Dict[str, pd.DataFrame]:
    """Run every named KPI query and return results keyed by query name.

    Args:
        db: Database wrapper connected to the analytics SQLite file.
        sql_file: Optional override for the KPI query file.

    Returns:
        Mapping of query name to result DataFrame.
    """
    sql_file = Path(sql_file) if sql_file else SQL_DIR / "kpi_queries.sql"
    results: Dict[str, pd.DataFrame] = {}

    for name, query in iter_named_queries(sql_file):
        try:
            results[name] = db.run_query(query)
            logger.info("KPI '%s': %d rows", name, len(results[name]))
        except Exception:
            logger.exception("KPI query '%s' failed - skipping", name)

    if not results:
        raise RuntimeError(f"No KPI queries executed successfully from {sql_file}")
    return results


def export_kpi_summary(kpis: Dict[str, pd.DataFrame], path: Path | str) -> Path:
    """Flatten the headline KPIs into a two-column CSV for reporting.

    Args:
        kpis: Output of :func:`compute_kpis`.
        path: Destination CSV path.

    Returns:
        Path of the exported file.
    """
    overall = kpis["overall_kpis"].iloc[0]
    summary = pd.DataFrame(
        {"kpi": overall.index.astype(str), "value": overall.values}
    )
    return save_dataframe(summary, path)


def log_headline_kpis(kpis: Dict[str, pd.DataFrame]) -> None:
    """Log the headline KPI values in a readable block."""
    overall = kpis["overall_kpis"].iloc[0]
    logger.info("=" * 55)
    logger.info("HEADLINE KPIs")
    logger.info("=" * 55)
    for key, value in overall.items():
        logger.info("%-38s %s", key, value)
    logger.info("=" * 55)
