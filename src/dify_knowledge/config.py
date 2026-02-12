"""
Configuration loader.

Loads settings from YAML config files and environment variables.
Environment variables take precedence (prefixed with DIFY_).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "default.yaml"


@dataclass
class APIConfig:
    """Dify API connection settings."""

    base_url: str = "http://localhost/v1"
    api_key: str = ""


@dataclass
class ChunkingConfig:
    """Default chunking parameters."""

    mode: str = "text_model"
    max_tokens: int = 500
    chunk_overlap: int = 50
    separator: str = "\n\n"


@dataclass
class RetrievalDefaults:
    """Default retrieval parameters."""

    search_method: str = "hybrid_search"
    top_k: int = 3
    score_threshold: float = 0.5
    score_threshold_enabled: bool = False


@dataclass
class MonitoringConfig:
    """Indexing monitoring parameters."""

    poll_interval_seconds: float = 5.0
    timeout_seconds: float = 600.0


@dataclass
class AppConfig:
    """Top-level application configuration."""

    api: APIConfig = field(default_factory=APIConfig)
    chunking: ChunkingConfig = field(default_factory=ChunkingConfig)
    retrieval: RetrievalDefaults = field(default_factory=RetrievalDefaults)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    log_level: str = "INFO"


def load_config(config_path: str | Path | None = None) -> AppConfig:
    """Load configuration from a YAML file, overridden by environment variables.

    Args:
        config_path: Path to YAML config file. Falls back to
            ``config/default.yaml`` if not specified.

    Returns:
        Populated AppConfig instance.
    """
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    raw: dict[str, Any] = {}

    if path.exists():
        logger.debug("Loading config from %s", path)
        with open(path) as f:
            raw = yaml.safe_load(f) or {}
    else:
        logger.debug("Config file not found at %s, using defaults", path)

    api_section = raw.get("api", {})
    chunking_section = raw.get("chunking", {})
    retrieval_section = raw.get("retrieval", {})
    monitoring_section = raw.get("monitoring", {})
    logging_section = raw.get("logging", {})

    config = AppConfig(
        api=APIConfig(
            base_url=os.environ.get("DIFY_BASE_URL", api_section.get("base_url", "http://localhost/v1")),
            api_key=os.environ.get("DIFY_API_KEY", api_section.get("api_key", "")),
        ),
        chunking=ChunkingConfig(
            mode=chunking_section.get("mode", "text_model"),
            max_tokens=int(chunking_section.get("max_tokens", 500)),
            chunk_overlap=int(chunking_section.get("chunk_overlap", 50)),
            separator=chunking_section.get("separator", "\n\n"),
        ),
        retrieval=RetrievalDefaults(
            search_method=retrieval_section.get("search_method", "hybrid_search"),
            top_k=int(retrieval_section.get("top_k", 3)),
            score_threshold=float(retrieval_section.get("score_threshold", 0.5)),
            score_threshold_enabled=bool(retrieval_section.get("score_threshold_enabled", False)),
        ),
        monitoring=MonitoringConfig(
            poll_interval_seconds=float(monitoring_section.get("poll_interval_seconds", 5.0)),
            timeout_seconds=float(monitoring_section.get("timeout_seconds", 600.0)),
        ),
        log_level=os.environ.get("DIFY_LOG_LEVEL", logging_section.get("level", "INFO")),
    )

    return config
