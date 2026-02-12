"""
Chunking strategy service (Workflow Step 3).

Provides helpers for configuring document processing rules
including chunking mode, separator, token limits, and pre-processing.
"""

from __future__ import annotations

import logging
from typing import Any

from dify_knowledge.api.datasets import DatasetAPI
from dify_knowledge.models.dataset import (
    ChunkingMode,
    PreProcessingRule,
    ProcessMode,
    ProcessRule,
    ProcessRuleResponse,
    Rules,
    Segmentation,
)

logger = logging.getLogger(__name__)


class ChunkingService:
    """Configure and inspect document chunking strategies.

    This service implements Step 3 of the knowledge base workflow:
    selecting and configuring how documents are split into segments.

    Args:
        api: Low-level dataset API client.
    """

    def __init__(self, api: DatasetAPI) -> None:
        self._api = api

    def get_default_rules(self) -> ProcessRuleResponse:
        """Fetch the platform's default processing rules.

        Returns:
            Default process rule configuration with system limits.
        """
        data = self._api.get_default_process_rule()
        return ProcessRuleResponse.model_validate(data)

    def get_document_rules(self, document_id: str) -> ProcessRuleResponse:
        """Fetch the processing rules applied to a specific document.

        Args:
            document_id: Target document.

        Returns:
            The document's process rule configuration.
        """
        data = self._api.get_document_process_rule(document_id)
        return ProcessRuleResponse.model_validate(data)

    @staticmethod
    def build_custom_rules(
        max_tokens: int = 500,
        chunk_overlap: int = 50,
        separator: str = "\n\n",
        remove_extra_spaces: bool = True,
        remove_urls_emails: bool = False,
    ) -> ProcessRule:
        """Build a custom chunking rule configuration.

        Args:
            max_tokens: Maximum tokens per chunk.
            chunk_overlap: Number of overlapping tokens between chunks.
            separator: String boundary for splitting text.
            remove_extra_spaces: Strip redundant whitespace.
            remove_urls_emails: Remove URLs and email addresses.

        Returns:
            A ProcessRule ready to use in document creation.

        Example:
            >>> rules = ChunkingService.build_custom_rules(
            ...     max_tokens=1000, chunk_overlap=100, separator="\\n"
            ... )
            >>> print(rules.mode)
            ProcessMode.CUSTOM
        """
        return ProcessRule(
            mode=ProcessMode.CUSTOM,
            rules=Rules(
                pre_processing_rules=[
                    PreProcessingRule(id="remove_extra_spaces", enabled=remove_extra_spaces),
                    PreProcessingRule(id="remove_urls_emails", enabled=remove_urls_emails),
                ],
                segmentation=Segmentation(
                    separator=separator,
                    max_tokens=max_tokens,
                    chunk_overlap=chunk_overlap,
                ),
            ),
        )

    @staticmethod
    def build_hierarchical_rules(
        parent_mode: str = "full-doc",
        parent_max_tokens: int = 2000,
        child_max_tokens: int = 500,
        child_chunk_overlap: int = 50,
    ) -> ProcessRule:
        """Build hierarchical (parent-child) chunking rules.

        In this mode, parent chunks provide broad context while
        child chunks enable precise retrieval.

        Args:
            parent_mode: "full-doc" uses the entire document as parent,
                "paragraph" splits into paragraph-level parents.
            parent_max_tokens: Token limit for parent chunks.
            child_max_tokens: Token limit for child chunks.
            child_chunk_overlap: Overlap between child chunks.

        Returns:
            A ProcessRule configured for hierarchical chunking.
        """
        return ProcessRule(
            mode=ProcessMode.HIERARCHICAL,
            rules=Rules(
                segmentation=Segmentation(
                    separator="\n\n",
                    max_tokens=parent_max_tokens,
                ),
                parent_mode=parent_mode,
                subchunk_segmentation=Segmentation(
                    separator="\n",
                    max_tokens=child_max_tokens,
                    chunk_overlap=child_chunk_overlap,
                ),
            ),
        )

    @staticmethod
    def describe_chunking_modes() -> dict[str, dict[str, Any]]:
        """Return a summary of available chunking modes and their use cases.

        Returns:
            Mapping of mode name to description and parameters.
        """
        return {
            ChunkingMode.TEXT: {
                "name": "General Text",
                "description": "Standard text splitting with configurable chunk size and overlap.",
                "best_for": "Most document types (articles, reports, manuals).",
                "key_params": ["max_tokens", "chunk_overlap", "separator"],
            },
            ChunkingMode.QA: {
                "name": "Question & Answer",
                "description": "Generates Q&A pairs from document content for structured retrieval.",
                "best_for": "FAQ documents, support knowledge bases.",
                "key_params": ["max_tokens"],
            },
            ChunkingMode.PARENT_CHILD: {
                "name": "Parent-Child (Hierarchical)",
                "description": "Creates nested chunks: parents for context, children for precision.",
                "best_for": "Long documents where context is important for understanding chunks.",
                "key_params": ["parent_mode", "parent_max_tokens", "child_max_tokens"],
            },
        }
