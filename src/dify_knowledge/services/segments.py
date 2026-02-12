"""
Segment management service (Workflow Step 5).

Provides CRUD operations for text segments within documents,
including metadata management and enable/disable toggling.
"""

from __future__ import annotations

import logging
from typing import Any

from dify_knowledge.api.datasets import DatasetAPI
from dify_knowledge.models.dataset import SegmentDetail, SegmentUpdater

logger = logging.getLogger(__name__)


class SegmentService:
    """Manage individual text segments within documents.

    This service implements Step 5 of the knowledge base workflow:
    browsing, editing, and managing segments after indexing.

    Args:
        api: Low-level dataset API client.
    """

    def __init__(self, api: DatasetAPI) -> None:
        self._api = api

    def list_segments(
        self,
        dataset_id: str,
        document_id: str,
        page: int = 1,
        limit: int = 20,
        keyword: str | None = None,
    ) -> list[SegmentDetail]:
        """List segments in a document with optional keyword filtering.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            page: Page number (1-indexed).
            limit: Maximum results per page.
            keyword: Optional search keyword.

        Returns:
            List of SegmentDetail objects.
        """
        data = self._api.list_segments(
            dataset_id, document_id, page=page, limit=limit, keyword=keyword
        )
        return [SegmentDetail.model_validate(s) for s in data.get("data", [])]

    def add_segment(
        self,
        dataset_id: str,
        document_id: str,
        content: str,
        answer: str | None = None,
        keywords: list[str] | None = None,
    ) -> dict[str, Any]:
        """Add a new segment to a document.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            content: Segment text content.
            answer: Optional answer (for QA-mode segments).
            keywords: Optional keywords for the segment.

        Returns:
            API response with the created segment details.
        """
        kwargs: dict[str, Any] = {}
        if answer is not None:
            kwargs["answer"] = answer
        if keywords is not None:
            kwargs["keywords"] = keywords
        return self._api.add_segment(dataset_id, document_id, content, **kwargs)

    def update_segment(
        self,
        dataset_id: str,
        document_id: str,
        segment_id: str,
        updater: SegmentUpdater,
    ) -> dict[str, Any]:
        """Update a segment's content, answer, or keywords.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            segment_id: Target segment ID.
            updater: Fields to update.

        Returns:
            API response.
        """
        return self._api.update_segment(
            dataset_id,
            document_id,
            segment_id,
            updater.model_dump(exclude_none=True),
        )

    def delete_segment(
        self, dataset_id: str, document_id: str, segment_id: str
    ) -> None:
        """Delete a segment from a document.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Parent document ID.
            segment_id: Segment to delete.
        """
        self._api.delete_segment(dataset_id, document_id, segment_id)
        logger.info("Deleted segment %s", segment_id)

    def enable_segment(
        self, dataset_id: str, document_id: str, segment_id: str
    ) -> None:
        """Enable a segment so it appears in retrieval results."""
        self._api.enable_segment(dataset_id, document_id, segment_id)

    def disable_segment(
        self, dataset_id: str, document_id: str, segment_id: str
    ) -> None:
        """Disable a segment so it is excluded from retrieval results."""
        self._api.disable_segment(dataset_id, document_id, segment_id)

    def set_document_metadata(
        self,
        dataset_id: str,
        document_id: str,
        doc_type: str,
        metadata: dict[str, Any],
    ) -> None:
        """Set the document type and metadata fields.

        Args:
            dataset_id: Parent dataset ID.
            document_id: Target document.
            doc_type: One of: book, web_page, paper, social_media_post,
                personal_document, business_document, im_chat_log.
            metadata: Key-value pairs for document metadata.
        """
        self._api.update_document_metadata(
            dataset_id, document_id, doc_type, metadata
        )
        logger.info(
            "Updated metadata for document %s: type=%s", document_id, doc_type
        )
