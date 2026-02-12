"""
High-level client that ties together all knowledge base management services.

This is the main entry point for users of the SDK. It provides a unified
interface to all six workflow steps.
"""

from __future__ import annotations

import logging
from pathlib import Path

from dify_knowledge.api.datasets import DatasetAPI
from dify_knowledge.api.http_client import DifyHTTPClient
from dify_knowledge.config import AppConfig, load_config
from dify_knowledge.services.chunking import ChunkingService
from dify_knowledge.services.documents import DocumentService
from dify_knowledge.services.indexing import IndexingMonitor
from dify_knowledge.services.retrieval import RetrievalService
from dify_knowledge.services.segments import SegmentService

logger = logging.getLogger(__name__)


class DifyKnowledgeClient:
    """Unified client for Dify knowledge base management.

    Provides access to all six workflow steps through service properties:
    1. ``datasets`` - Create and manage datasets (Step 1)
    2. ``datasets`` - Upload and add documents (Step 2)
    3. ``chunking`` - Configure chunking strategies (Step 3)
    4. ``indexing`` - Monitor indexing progress (Step 4)
    5. ``segments`` - Manage segments and metadata (Step 5)
    6. ``retrieval`` - Test retrieval quality (Step 6)

    Args:
        base_url: Dify API base URL.
        api_key: API key for authentication.
        config_path: Optional path to YAML config file.

    Example:
        >>> client = DifyKnowledgeClient(
        ...     base_url="http://localhost/v1",
        ...     api_key="dataset-abc123",
        ... )
        >>> ds = client.datasets.create_dataset("My Knowledge Base")
        >>> print(ds.id)
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        config_path: str | Path | None = None,
    ) -> None:
        self._config = load_config(config_path)

        resolved_url = base_url or self._config.api.base_url
        resolved_key = api_key or self._config.api.api_key

        if not resolved_key:
            raise ValueError(
                "API key is required. Pass api_key= or set DIFY_API_KEY environment variable."
            )

        # Set up logging
        logging.basicConfig(
            level=getattr(logging, self._config.log_level, logging.INFO),
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        )

        # Build layers
        self._http = DifyHTTPClient(resolved_url, resolved_key)
        self._api = DatasetAPI(self._http)

        # Service instances
        self._datasets = DocumentService(self._api)
        self._chunking = ChunkingService(self._api)
        self._indexing = IndexingMonitor(
            self._api,
            poll_interval=self._config.monitoring.poll_interval_seconds,
            timeout=self._config.monitoring.timeout_seconds,
        )
        self._segments = SegmentService(self._api)
        self._retrieval = RetrievalService(self._api)

    @property
    def config(self) -> AppConfig:
        """Current application configuration."""
        return self._config

    @property
    def datasets(self) -> DocumentService:
        """Dataset and document management (Steps 1-2)."""
        return self._datasets

    @property
    def chunking(self) -> ChunkingService:
        """Chunking strategy configuration (Step 3)."""
        return self._chunking

    @property
    def indexing(self) -> IndexingMonitor:
        """Indexing progress monitoring (Step 4)."""
        return self._indexing

    @property
    def segments(self) -> SegmentService:
        """Segment management (Step 5)."""
        return self._segments

    @property
    def retrieval(self) -> RetrievalService:
        """Retrieval quality testing (Step 6)."""
        return self._retrieval

    def __repr__(self) -> str:
        return f"DifyKnowledgeClient(base_url={self._http.base_url!r})"
