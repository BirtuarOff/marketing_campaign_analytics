"""Configuration management for the Marketing Campaign Analytics project.

Loads settings from ``config/config.yaml`` and allows selected values to be
overridden through environment variables (loaded from a ``.env`` file when
present). This keeps credentials and machine-specific paths out of version
control while providing sensible defaults for local development.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict

import yaml
from dotenv import load_dotenv

# Project root = two levels up from this file (src/config.py -> project root)
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH: Path = PROJECT_ROOT / "config" / "config.yaml"

# Environment variables that may override YAML values.
ENV_OVERRIDES: Dict[str, tuple] = {
    "MCA_RAW_DATA_PATH": ("data", "raw_path"),
    "MCA_DB_PATH": ("database", "path"),
    "MCA_LOG_LEVEL": ("logging", "level"),
}


@dataclass(frozen=True)
class Config:
    """Immutable container for all project configuration values."""

    project_name: str
    version: str
    raw_data_path: Path
    processed_data_path: Path
    separator: str
    encoding: str
    db_path: Path
    table_name: str
    reference_year: int
    max_customer_age: int
    max_income: float
    rfm_segments: int
    figures_dir: Path
    dashboard_path: Path
    kpi_export_path: Path
    log_level: str
    log_file: Path
    log_format: str
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)


def _apply_env_overrides(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Apply environment-variable overrides onto the raw YAML dictionary.

    Args:
        cfg: Parsed YAML configuration dictionary.

    Returns:
        The same dictionary with any overrides applied in place.
    """
    for env_var, (section, key) in ENV_OVERRIDES.items():
        value = os.getenv(env_var)
        if value:
            cfg.setdefault(section, {})[key] = value
    return cfg


def load_config(config_path: Path | str = DEFAULT_CONFIG_PATH) -> Config:
    """Load, validate and return the project configuration.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        A fully populated :class:`Config` instance with absolute paths.

    Raises:
        FileNotFoundError: If the configuration file does not exist.
        KeyError: If a required configuration key is missing.
    """
    load_dotenv(PROJECT_ROOT / ".env")

    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as fh:
        cfg: Dict[str, Any] = yaml.safe_load(fh)

    cfg = _apply_env_overrides(cfg)

    def _abs(relative: str) -> Path:
        """Resolve a config path relative to the project root."""
        path = Path(relative)
        return path if path.is_absolute() else PROJECT_ROOT / path

    return Config(
        project_name=cfg["project"]["name"],
        version=cfg["project"]["version"],
        raw_data_path=_abs(cfg["data"]["raw_path"]),
        processed_data_path=_abs(cfg["data"]["processed_path"]),
        separator=cfg["data"]["separator"],
        encoding=cfg["data"]["encoding"],
        db_path=_abs(cfg["database"]["path"]),
        table_name=cfg["database"]["table_name"],
        reference_year=int(cfg["analysis"]["reference_year"]),
        max_customer_age=int(cfg["analysis"]["max_customer_age"]),
        max_income=float(cfg["analysis"]["max_income"]),
        rfm_segments=int(cfg["analysis"]["rfm_segments"]),
        figures_dir=_abs(cfg["reports"]["figures_dir"]),
        dashboard_path=_abs(cfg["reports"]["dashboard_path"]),
        kpi_export_path=_abs(cfg["reports"]["kpi_export_path"]),
        log_level=cfg["logging"]["level"],
        log_file=_abs(cfg["logging"]["file"]),
        log_format=cfg["logging"]["format"],
        raw=cfg,
    )
