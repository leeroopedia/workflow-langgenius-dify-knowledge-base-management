"""
Indexing monitoring service (Workflow Step 4).

Polls the Dify API to track asynchronous document processing
through parsing, chunking, embedding, and indexing stages.
"""

from __future__ import annotations

import logging
import time
from typing import Callable

from dify_knowledge.api.datasets import DatasetAPI
from dify_knowledge.models.dataset import DocumentIndexingStatus, IndexingStatusResponse

logger = logging.getLogger(__name__)


class IndexingMonitor:
    """Monitor and wait for document indexing completion.

    This service implements Step 4 of the knowledge base workflow:
    tracking documents through the asynchronous processing pipeline.

    Args:
        api: Low-level dataset API client.
        poll_interval: Seconds between status polls.
        timeout: Maximum seconds to wait before raising TimeoutError.
    """

    TERMINAL_STATUSES = {
        DocumentIndexingStatus.COMPLETED,
        DocumentIndexingStatus.ERROR,
        DocumentIndexingStatus.PAUSED,
    }

    def __init__(
        self,
        api: DatasetAPI,
        poll_interval: float = 5.0,
        timeout: float = 600.0,
    ) -> None:
        self._api = api
        self.poll_interval = poll_interval
        self.timeout = timeout

    def get_status(
        self, dataset_id: str, document_id: str
    ) -> IndexingStatusResponse:
        """Fetch current indexing status for a document.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Target document ID.

        Returns:
            Current indexing status with progress details.
        """
        data = self._api.get_indexing_status(dataset_id, document_id)
        return IndexingStatusResponse.model_validate(data)

    def get_batch_status(
        self, dataset_id: str, batch_id: str
    ) -> list[IndexingStatusResponse]:
        """Fetch indexing status for all documents in a batch.

        Args:
            dataset_id: Parent dataset ID.
            batch_id: Batch ID from document creation.

        Returns:
            List of indexing status objects.
        """
        data = self._api.get_indexing_status_batch(dataset_id, batch_id)
        return [
            IndexingStatusResponse.model_validate(item)
            for item in data.get("data", [])
        ]

    def wait_for_completion(
        self,
        dataset_id: str,
        document_id: str,
        on_progress: Callable[[IndexingStatusResponse], None] | None = None,
    ) -> IndexingStatusResponse:
        """Block until a document's indexing reaches a terminal state.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Target document ID.
            on_progress: Optional callback invoked on each poll with the
                current status. Useful for progress bars or logging.

        Returns:
            Final indexing status.

        Raises:
            TimeoutError: If indexing doesn't complete within the timeout.
            RuntimeError: If indexing ends with an error.
        """
        start = time.monotonic()
        logger.info(
            "Waiting for indexing: dataset=%s doc=%s (timeout=%ss)",
            dataset_id,
            document_id,
            self.timeout,
        )

        while True:
            status = self.get_status(dataset_id, document_id)

            if on_progress:
                on_progress(status)

            logger.info(
                "Indexing %s: %s (%.1f%% - %d/%d segments)",
                document_id[:8],
                status.indexing_status.value,
                status.progress_pct,
                status.completed_segments,
                status.total_segments,
            )

            if status.indexing_status in self.TERMINAL_STATUSES:
                if status.is_error:
                    raise RuntimeError(
                        f"Indexing failed for document {document_id}: {status.error}"
                    )
                return status

            elapsed = time.monotonic() - start
            if elapsed >= self.timeout:
                raise TimeoutError(
                    f"Indexing timed out after {self.timeout}s for document "
                    f"{document_id} (status: {status.indexing_status.value})"
                )

            time.sleep(self.poll_interval)

    def wait_for_batch(
        self,
        dataset_id: str,
        batch_id: str,
        on_progress: Callable[[list[IndexingStatusResponse]], None] | None = None,
    ) -> list[IndexingStatusResponse]:
        """Block until all documents in a batch reach terminal states.

        Args:
            dataset_id: Parent dataset ID.
            batch_id: Batch ID from document creation.
            on_progress: Optional callback with the full status list.

        Returns:
            Final list of indexing statuses.

        Raises:
            TimeoutError: If any document doesn't complete within timeout.
        """
        start = time.monotonic()
        logger.info("Waiting for batch %s in dataset %s", batch_id, dataset_id)

        while True:
            statuses = self.get_batch_status(dataset_id, batch_id)

            if on_progress:
                on_progress(statuses)

            all_terminal = all(
                s.indexing_status in self.TERMINAL_STATUSES for s in statuses
            )
            if all_terminal:
                errors = [s for s in statuses if s.is_error]
                if errors:
                    logger.warning("%d documents failed indexing", len(errors))
                return statuses

            elapsed = time.monotonic() - start
            if elapsed >= self.timeout:
                pending = [
                    s
                    for s in statuses
                    if s.indexing_status not in self.TERMINAL_STATUSES
                ]
                raise TimeoutError(
                    f"Batch indexing timed out after {self.timeout}s. "
                    f"{len(pending)} documents still processing."
                )

            time.sleep(self.poll_interval)

    def pause(self, dataset_id: str, document_id: str) -> None:
        """Pause indexing for a document."""
        self._api.pause_indexing(dataset_id, document_id)

    def resume(self, dataset_id: str, document_id: str) -> None:
        """Resume indexing for a paused document."""
        self._api.resume_indexing(dataset_id, document_id)
