"""Marketing Campaign Analytics - pipeline entrypoint.

Orchestrates the full workflow:

    raw CSV -> clean & feature-engineer -> SQLite -> SQL KPIs -> HTML dashboard

Usage:
    python main.py [--config config/config.yaml]
"""

from __future__ import annotations

import argparse
import sys

from src.config import DEFAULT_CONFIG_PATH, load_config
from src.dashboard import build_dashboard
from src.data_cleaning import add_rfm_segments, clean_data
from src.data_loader import load_raw_data
from src.database import Database
from src.kpis import compute_kpis, export_kpi_summary, log_headline_kpis
from src.logger import get_logger, setup_logging
from src.utils import save_dataframe

SQL_VIEWS = "sql/create_views.sql"


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Run the marketing analytics pipeline.")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="Path to the YAML configuration file.",
    )
    return parser.parse_args()


def main() -> int:
    """Run the end-to-end pipeline.

    Returns:
        Process exit code (0 = success, 1 = failure).
    """
    args = parse_args()

    try:
        cfg = load_config(args.config)
    except (FileNotFoundError, KeyError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    setup_logging(cfg.log_level, cfg.log_file, cfg.log_format)
    logger = get_logger("pipeline")
    logger.info("Starting %s v%s", cfg.project_name, cfg.version)

    try:
        # 1. Extract
        raw = load_raw_data(cfg.raw_data_path, cfg.separator, cfg.encoding)

        # 2. Transform
        clean = clean_data(raw, cfg)
        clean = add_rfm_segments(clean, cfg.rfm_segments)
        save_dataframe(clean, cfg.processed_data_path)

        # 3. Load
        db = Database(cfg.db_path)
        db.load_dataframe(clean, cfg.table_name)
        db.execute_script(SQL_VIEWS)

        # 4. Analyse (SQL KPIs)
        kpis = compute_kpis(db)
        log_headline_kpis(kpis)
        export_kpi_summary(kpis, cfg.kpi_export_path)

        # 5. Visualise
        dashboard = build_dashboard(kpis, cfg.dashboard_path, cfg.figures_dir)
        logger.info("Pipeline finished successfully. Open %s in a browser.", dashboard)
        return 0

    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1
    except Exception:  # noqa: BLE001 - top-level guard
        logger.exception("Pipeline failed with an unexpected error")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
