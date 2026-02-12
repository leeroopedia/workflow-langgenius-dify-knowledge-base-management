"""
Document management service (Workflow Steps 1-2).

Handles dataset creation and document upload/ingestion from
files, web URLs, and Notion pages.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from dify_knowledge.api.datasets import DatasetAPI
from dify_knowledge.models.dataset import (
    ChunkingMode,
    CreateDocumentRequest,
    CreateDocumentResponse,
    DataSet,
    DataSource,
    DataSourceFileInfo,
    DataSourceInfoList,
    DataSourceType,
    ProcessRule,
    RetrievalConfig,
)

logger = logging.getLogger(__name__)


class DocumentService:
    """Manages dataset creation and document ingestion.

    This service implements Steps 1 and 2 of the knowledge base workflow:
    creating datasets and uploading documents from various sources.

    Args:
        api: Low-level dataset API client.
    """

    def __init__(self, api: DatasetAPI) -> None:
        self._api = api

    def create_dataset(self, name: str) -> DataSet:
        """Create an empty knowledge base.

        Args:
            name: Human-readable dataset name.

        Returns:
            The newly created DataSet.
        """
        data = self._api.create_empty_dataset(name)
        return DataSet.model_validate(data)

    def list_datasets(self, page: int = 1, limit: int = 20) -> list[DataSet]:
        """List existing datasets with pagination.

        Args:
            page: Page number (1-indexed).
            limit: Maximum results per page.

        Returns:
            List of DataSet objects.
        """
        data = self._api.list_datasets(page=page, limit=limit)
        return [DataSet.model_validate(d) for d in data.get("data", [])]

    def get_dataset(self, dataset_id: str) -> DataSet:
        """Fetch a single dataset by ID.

        Args:
            dataset_id: The dataset's unique identifier.

        Returns:
            The DataSet object.
        """
        data = self._api.get_dataset(dataset_id)
        return DataSet.model_validate(data)

    def delete_dataset(self, dataset_id: str) -> None:
        """Delete a dataset and all its documents.

        Args:
            dataset_id: The dataset to delete.
        """
        self._api.delete_dataset(dataset_id)
        logger.info("Deleted dataset %s", dataset_id)

    def add_document_from_file(
        self,
        dataset_id: str,
        file_path: str | Path,
        chunking_mode: ChunkingMode = ChunkingMode.TEXT,
        doc_language: str = "English",
        process_rule: ProcessRule | None = None,
        retrieval_config: RetrievalConfig | None = None,
        embedding_model: str = "text-embedding-3-small",
        embedding_provider: str = "openai",
    ) -> CreateDocumentResponse:
        """Upload a local file and add it as a document.

        This is a convenience method that handles file upload and document
        creation in a single call.

        Args:
            dataset_id: Target dataset ID.
            file_path: Path to the local file to upload.
            chunking_mode: How to split the document.
            doc_language: Document language.
            process_rule: Custom chunking rules (uses defaults if None).
            retrieval_config: Retrieval configuration (uses defaults if None).
            embedding_model: Embedding model name.
            embedding_provider: Embedding model provider.

        Returns:
            Response with batch ID for tracking indexing progress.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        logger.info("Uploading file: %s", file_path.name)
        file_data = self._api.upload_file(str(file_path))
        file_id = file_data.get("id", "")
        if not file_id:
            raise ValueError(f"Upload failed: no file ID returned for {file_path}")

        return self._create_document(
            dataset_id=dataset_id,
            data_source=DataSource(
                type=DataSourceType.FILE,
                info_list=DataSourceInfoList(
                    data_source_type=DataSourceType.FILE,
                    file_info_list=DataSourceFileInfo(file_ids=[file_id]),
                ),
            ),
            chunking_mode=chunking_mode,
            doc_language=doc_language,
            process_rule=process_rule,
            retrieval_config=retrieval_config,
            embedding_model=embedding_model,
            embedding_provider=embedding_provider,
        )

    def add_document_from_web(
        self,
        dataset_id: str,
        urls: list[str],
        provider: str = "firecrawl",
        job_id: str = "",
        chunking_mode: ChunkingMode = ChunkingMode.TEXT,
        doc_language: str = "English",
        embedding_model: str = "text-embedding-3-small",
        embedding_provider: str = "openai",
    ) -> CreateDocumentResponse:
        """Add a document by crawling web URLs.

        Args:
            dataset_id: Target dataset ID.
            urls: List of URLs to crawl.
            provider: Web crawl provider (firecrawl, jinareader, watercrawl).
            job_id: Crawl job ID from a previous crawl task.
            chunking_mode: How to split the crawled content.
            doc_language: Content language.
            embedding_model: Embedding model name.
            embedding_provider: Embedding model provider.

        Returns:
            Response with batch ID.
        """
        from dify_knowledge.models.dataset import DataSourceWebInfo

        return self._create_document(
            dataset_id=dataset_id,
            data_source=DataSource(
                type=DataSourceType.WEB,
                info_list=DataSourceInfoList(
                    data_source_type=DataSourceType.WEB,
                    website_info_list=DataSourceWebInfo(
                        provider=provider, job_id=job_id, urls=urls
                    ),
                ),
            ),
            chunking_mode=chunking_mode,
            doc_language=doc_language,
            embedding_model=embedding_model,
            embedding_provider=embedding_provider,
        )

    def _create_document(
        self,
        dataset_id: str,
        data_source: DataSource,
        chunking_mode: ChunkingMode,
        doc_language: str,
        process_rule: ProcessRule | None = None,
        retrieval_config: RetrievalConfig | None = None,
        embedding_model: str = "text-embedding-3-small",
        embedding_provider: str = "openai",
    ) -> CreateDocumentResponse:
        """Internal method to create a document with the given data source."""
        request = CreateDocumentRequest(
            data_source=data_source,
            doc_form=chunking_mode,
            doc_language=doc_language,
            process_rule=process_rule or ProcessRule(),
            retrieval_model=retrieval_config or RetrievalConfig(),
            embedding_model=embedding_model,
            embedding_model_provider=embedding_provider,
        )
        data = self._api.create_document(
            dataset_id, request.model_dump(exclude_none=True)
        )
        return CreateDocumentResponse.model_validate(data)
