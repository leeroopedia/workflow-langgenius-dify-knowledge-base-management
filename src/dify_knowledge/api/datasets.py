"""
API operations for Dify dataset (knowledge base) management.

Maps to the endpoints in ``web/service/datasets.ts`` from the Dify source.
"""

from __future__ import annotations

import logging
from typing import Any

from dify_knowledge.api.http_client import DifyHTTPClient

logger = logging.getLogger(__name__)


class DatasetAPI:
    """Low-level API methods for dataset CRUD, document management,
    indexing, segments, and hit testing.

    Args:
        http: Configured HTTP client.
    """

    def __init__(self, http: DifyHTTPClient) -> None:
        self._http = http

    # --- Dataset CRUD ---

    def create_empty_dataset(self, name: str) -> dict[str, Any]:
        """Create a new empty dataset.

        Args:
            name: Human-readable name for the dataset.

        Returns:
            Full dataset object from the API.
        """
        logger.info("Creating dataset: %s", name)
        return self._http.post("/datasets", json={"name": name})

    def get_dataset(self, dataset_id: str) -> dict[str, Any]:
        """Fetch a dataset by ID."""
        return self._http.get(f"/datasets/{dataset_id}")

    def list_datasets(self, page: int = 1, limit: int = 20) -> dict[str, Any]:
        """List datasets with pagination."""
        return self._http.get("/datasets", params={"page": page, "limit": limit})

    def update_dataset(self, dataset_id: str, **fields: Any) -> dict[str, Any]:
        """Update dataset settings.

        Args:
            dataset_id: Target dataset ID.
            **fields: Fields to update (name, description, permission, etc.).

        Returns:
            Updated dataset object.
        """
        logger.info("Updating dataset %s: %s", dataset_id, list(fields.keys()))
        return self._http.patch(f"/datasets/{dataset_id}", json=fields)

    def delete_dataset(self, dataset_id: str) -> dict[str, Any]:
        """Delete a dataset."""
        logger.warning("Deleting dataset %s", dataset_id)
        return self._http.delete(f"/datasets/{dataset_id}")

    # --- Document Management ---

    def create_document(
        self, dataset_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        """Add a document to an existing dataset.

        Args:
            dataset_id: Target dataset ID.
            body: CreateDocumentRequest payload.

        Returns:
            Response with batch ID and document details.
        """
        logger.info("Creating document in dataset %s", dataset_id)
        return self._http.post(f"/datasets/{dataset_id}/documents", json=body)

    def create_first_document(self, body: dict[str, Any]) -> dict[str, Any]:
        """Create a dataset and its first document in one call.

        Args:
            body: CreateDocumentRequest payload (dataset is created implicitly).

        Returns:
            Response with new dataset, batch ID, and document details.
        """
        logger.info("Creating dataset with initial document")
        return self._http.post("/datasets/init", json=body)

    def upload_file(self, file_path: str) -> dict[str, Any]:
        """Upload a file to Dify's file storage.

        Args:
            file_path: Local path to the file.

        Returns:
            File metadata including the file ID for use in document creation.
        """
        return self._http.upload_file("/files/upload", file_path)

    # --- Chunking / Process Rules ---

    def get_default_process_rule(self) -> dict[str, Any]:
        """Fetch the default processing (chunking) rules."""
        return self._http.get("/datasets/process-rule")

    def get_document_process_rule(self, document_id: str) -> dict[str, Any]:
        """Fetch the processing rules applied to a specific document.

        Args:
            document_id: Target document ID.
        """
        return self._http.get(
            "/datasets/process-rule", params={"document_id": document_id}
        )

    # --- Indexing Status ---

    def get_indexing_status(
        self, dataset_id: str, document_id: str
    ) -> dict[str, Any]:
        """Check indexing status for a single document.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Target document ID.

        Returns:
            Indexing status with progress counts.
        """
        return self._http.get(
            f"/datasets/{dataset_id}/documents/{document_id}/indexing-status"
        )

    def get_indexing_status_batch(
        self, dataset_id: str, batch_id: str
    ) -> dict[str, Any]:
        """Check indexing status for a batch of documents.

        Args:
            dataset_id: Parent dataset ID.
            batch_id: Batch ID returned from document creation.
        """
        return self._http.get(
            f"/datasets/{dataset_id}/batch/{batch_id}/indexing-status"
        )

    def pause_indexing(self, dataset_id: str, document_id: str) -> dict[str, Any]:
        """Pause indexing for a document."""
        logger.info("Pausing indexing: dataset=%s doc=%s", dataset_id, document_id)
        return self._http.patch(
            f"/datasets/{dataset_id}/documents/{document_id}/processing/pause"
        )

    def resume_indexing(self, dataset_id: str, document_id: str) -> dict[str, Any]:
        """Resume indexing for a paused document."""
        logger.info("Resuming indexing: dataset=%s doc=%s", dataset_id, document_id)
        return self._http.patch(
            f"/datasets/{dataset_id}/documents/{document_id}/processing/resume"
        )

    # --- Segments ---

    def list_segments(
        self,
        dataset_id: str,
        document_id: str,
        page: int = 1,
        limit: int = 20,
        keyword: str | None = None,
    ) -> dict[str, Any]:
        """List segments in a document.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            page: Page number (1-indexed).
            limit: Results per page.
            keyword: Optional keyword filter.
        """
        params: dict[str, Any] = {"page": page, "limit": limit}
        if keyword:
            params["keyword"] = keyword
        return self._http.get(
            f"/datasets/{dataset_id}/documents/{document_id}/segments",
            params=params,
        )

    def add_segment(
        self, dataset_id: str, document_id: str, content: str, **kwargs: Any
    ) -> dict[str, Any]:
        """Add a new segment to a document.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            content: Segment text content.
            **kwargs: Optional fields (answer, keywords).
        """
        body = {"content": content, **kwargs}
        return self._http.post(
            f"/datasets/{dataset_id}/documents/{document_id}/segments",
            json=body,
        )

    def update_segment(
        self,
        dataset_id: str,
        document_id: str,
        segment_id: str,
        body: dict[str, Any],
    ) -> dict[str, Any]:
        """Update a segment's content or metadata.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            segment_id: Target segment ID.
            body: Fields to update (content, answer, keywords).
        """
        return self._http.patch(
            f"/datasets/{dataset_id}/documents/{document_id}/segments/{segment_id}",
            json=body,
        )

    def delete_segment(
        self, dataset_id: str, document_id: str, segment_id: str
    ) -> dict[str, Any]:
        """Delete a segment."""
        return self._http.delete(
            f"/datasets/{dataset_id}/documents/{document_id}/segments/{segment_id}"
        )

    def enable_segment(
        self, dataset_id: str, document_id: str, segment_id: str
    ) -> dict[str, Any]:
        """Enable a segment for retrieval."""
        return self._http.patch(
            f"/datasets/{dataset_id}/documents/{document_id}/segments/{segment_id}/enable"
        )

    def disable_segment(
        self, dataset_id: str, document_id: str, segment_id: str
    ) -> dict[str, Any]:
        """Disable a segment from retrieval."""
        return self._http.patch(
            f"/datasets/{dataset_id}/documents/{document_id}/segments/{segment_id}/disable"
        )

    # --- Metadata ---

    def update_document_metadata(
        self,
        dataset_id: str,
        document_id: str,
        doc_type: str,
        doc_metadata: dict[str, Any],
    ) -> dict[str, Any]:
        """Set document type and metadata fields.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Target document ID.
            doc_type: Document type (book, web_page, paper, etc.).
            doc_metadata: Key-value metadata pairs.
        """
        return self._http.put(
            f"/datasets/{dataset_id}/documents/{document_id}/metadata",
            json={"doc_type": doc_type, "doc_metadata": doc_metadata},
        )

    # --- Hit Testing ---

    def hit_testing(
        self,
        dataset_id: str,
        query_text: str,
        retrieval_model: dict[str, Any],
    ) -> dict[str, Any]:
        """Run retrieval hit testing against a dataset.

        Args:
            dataset_id: Target dataset ID.
            query_text: Natural language query.
            retrieval_model: Retrieval configuration dict.

        Returns:
            Query results with matched segments and scores.
        """
        logger.info("Hit testing on dataset %s: %s", dataset_id, query_text[:50])
        return self._http.post(
            f"/datasets/{dataset_id}/hit-testing",
            json={"query": query_text, "retrieval_model": retrieval_model},
        )

    def get_testing_records(
        self, dataset_id: str, page: int = 1, limit: int = 20
    ) -> dict[str, Any]:
        """Fetch historical hit testing records.

        Args:
            dataset_id: Target dataset ID.
            page: Page number.
            limit: Results per page.
        """
        return self._http.get(
            f"/datasets/{dataset_id}/queries",
            params={"page": page, "limit": limit},
        )
