"""
Retrieval testing service (Workflow Step 6).

Provides hit testing to evaluate retrieval quality against
a knowledge base, with configurable search strategies.
"""

from __future__ import annotations

import logging
from typing import Any

from dify_knowledge.api.datasets import DatasetAPI
from dify_knowledge.models.dataset import HitTestingResponse, RetrievalConfig, SearchMethod

logger = logging.getLogger(__name__)


class RetrievalService:
    """Test and evaluate retrieval quality for a knowledge base.

    This service implements Step 6 of the knowledge base workflow:
    running queries against the dataset and inspecting results.

    Args:
        api: Low-level dataset API client.
    """

    def __init__(self, api: DatasetAPI) -> None:
        self._api = api

    def hit_test(
        self,
        dataset_id: str,
        query: str,
        search_method: SearchMethod = SearchMethod.HYBRID,
        top_k: int = 3,
        score_threshold: float = 0.5,
        score_threshold_enabled: bool = False,
    ) -> HitTestingResponse:
        """Run a retrieval test query against a dataset.

        Args:
            dataset_id: Target knowledge base ID.
            query: Natural language test query.
            search_method: Retrieval strategy.
            top_k: Maximum number of results to return.
            score_threshold: Minimum relevance score.
            score_threshold_enabled: Whether to apply score filtering.

        Returns:
            Hit testing results with matched segments and scores.

        Example:
            >>> results = retrieval.hit_test(
            ...     dataset_id="abc123",
            ...     query="How do I configure logging?",
            ...     search_method=SearchMethod.HYBRID,
            ...     top_k=5,
            ... )
            >>> for record in results.records:
            ...     print(f"Score: {record.score:.3f}")
        """
        config = RetrievalConfig(
            search_method=search_method,
            top_k=top_k,
            score_threshold=score_threshold,
            score_threshold_enabled=score_threshold_enabled,
        )
        data = self._api.hit_testing(
            dataset_id, query, config.model_dump(exclude_none=True)
        )
        return HitTestingResponse.model_validate(data)

    def compare_search_methods(
        self,
        dataset_id: str,
        query: str,
        top_k: int = 5,
    ) -> dict[str, HitTestingResponse]:
        """Run the same query across all search methods for comparison.

        Useful for tuning retrieval strategy selection.

        Args:
            dataset_id: Target knowledge base ID.
            query: Test query.
            top_k: Results per method.

        Returns:
            Mapping of search method name to hit testing results.
        """
        results: dict[str, HitTestingResponse] = {}
        for method in SearchMethod:
            logger.info("Testing %s with method %s", query[:30], method.value)
            results[method.value] = self.hit_test(
                dataset_id=dataset_id,
                query=query,
                search_method=method,
                top_k=top_k,
            )
        return results

    def get_testing_history(
        self, dataset_id: str, page: int = 1, limit: int = 20
    ) -> dict[str, Any]:
        """Fetch historical hit testing records.

        Args:
            dataset_id: Target dataset.
            page: Page number.
            limit: Results per page.

        Returns:
            Raw API response with testing records.
        """
        return self._api.get_testing_records(dataset_id, page=page, limit=limit)
