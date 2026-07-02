"""SQLite persistence and SQL query layer.

The cleaned dataset is materialised into a local SQLite database so that all
KPIs can be computed with plain SQL - mirroring how the analysis would run
against a production warehouse (Postgres/BigQuery/Snowflake).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterator

import pandas as pd

from src.logger import get_logger
from src.utils import ensure_dir, timeit

logger = get_logger(__name__)


class Database:
    """Thin wrapper around a SQLite database for analytics workloads."""

    def __init__(self, db_path: Path | str) -> None:
        """Initialise the database wrapper.

        Args:
            db_path: Location of the SQLite file (created if missing).
        """
        self.db_path = Path(db_path)
        ensure_dir(self.db_path.parent)

    def _connect(self) -> sqlite3.Connection:
        """Open a new SQLite connection."""
        return sqlite3.connect(self.db_path)

    @timeit
    def load_dataframe(self, df: pd.DataFrame, table_name: str) -> int:
        """Replace ``table_name`` with the contents of ``df``.

        Args:
            df: DataFrame to persist.
            table_name: Destination table name.

        Returns:
            Number of rows written.
        """
        with self._connect() as conn:
            df.to_sql(table_name, conn, if_exists="replace", index=False)
        logger.info("Wrote %d rows to table '%s' (%s)", len(df), table_name, self.db_path)
        return len(df)

    def run_query(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        """Execute a SELECT statement and return the result as a DataFrame.

        Args:
            sql: SQL query text.
            params: Optional bound parameters.

        Returns:
            Query result as a DataFrame.

        Raises:
            sqlite3.Error: If the query fails.
        """
        try:
            with self._connect() as conn:
                return pd.read_sql_query(sql, conn, params=params)
        except sqlite3.Error:
            logger.exception("Query failed:\n%s", sql)
            raise

    def execute_script(self, script_path: Path | str) -> None:
        """Execute a multi-statement SQL script file (DDL, indexes, views).

        Args:
            script_path: Path to a ``.sql`` file.
        """
        script_path = Path(script_path)
        sql = script_path.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(sql)
        logger.info("Executed SQL script: %s", script_path.name)


def iter_named_queries(sql_file: Path | str) -> Iterator[tuple[str, str]]:
    """Yield ``(name, query)`` pairs from an annotated SQL file.

    Queries are delimited by comment headers of the form ``-- name: my_query``.

    Args:
        sql_file: Path to the annotated SQL file.

    Yields:
        Tuples of query name and query text.
    """
    text = Path(sql_file).read_text(encoding="utf-8")
    name: str | None = None
    buffer: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("-- name:"):
            if name and buffer:
                yield name, "\n".join(buffer).strip()
            name = stripped.split(":", 1)[1].strip()
            buffer = []
        elif name is not None:
            buffer.append(line)

    if name and buffer:
        yield name, "\n".join(buffer).strip()
