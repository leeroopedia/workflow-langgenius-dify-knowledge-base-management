"""Tests for domain models."""

import pytest

from dify_knowledge.models.dataset import (
    ChunkingMode,
    DataSet,
    DocumentIndexingStatus,
    IndexingStatusResponse,
    ProcessMode,
    ProcessRule,
    RetrievalConfig,
    Rules,
    SearchMethod,
    Segmentation,
)


class TestDataSet:
    def test_create_minimal(self) -> None:
        ds = DataSet(id="ds-1", name="Test KB")
        assert ds.id == "ds-1"
        assert ds.name == "Test KB"
        assert ds.document_count == 0

    def test_from_api_response(self) -> None:
        data = {
            "id": "ds-abc",
            "name": "Production KB",
            "description": "Knowledge base for production docs",
            "permission": "only_me",
            "doc_form": "text_model",
            "document_count": 42,
            "word_count": 100000,
        }
        ds = DataSet.model_validate(data)
        assert ds.id == "ds-abc"
        assert ds.document_count == 42
        assert ds.doc_form == ChunkingMode.TEXT


class TestIndexingStatus:
    def test_progress_calculation(self) -> None:
        status = IndexingStatusResponse(
            id="doc-1",
            indexing_status=DocumentIndexingStatus.INDEXING,
            completed_segments=50,
            total_segments=100,
        )
        assert status.progress_pct == 50.0
        assert not status.is_complete
        assert not status.is_error

    def test_completed_status(self) -> None:
        status = IndexingStatusResponse(
            id="doc-2",
            indexing_status=DocumentIndexingStatus.COMPLETED,
            completed_segments=100,
            total_segments=100,
        )
        assert status.is_complete
        assert status.progress_pct == 100.0

    def test_error_status(self) -> None:
        status = IndexingStatusResponse(
            id="doc-3",
            indexing_status=DocumentIndexingStatus.ERROR,
            error="embedding model unavailable",
        )
        assert status.is_error

    def test_zero_segments_progress(self) -> None:
        status = IndexingStatusResponse(
            id="doc-4",
            indexing_status=DocumentIndexingStatus.WAITING,
        )
        assert status.progress_pct == 0.0


class TestProcessRule:
    def test_default_rule(self) -> None:
        rule = ProcessRule()
        assert rule.mode == ProcessMode.CUSTOM
        assert rule.rules.segmentation.max_tokens == 500

    def test_custom_rule(self) -> None:
        rule = ProcessRule(
            mode=ProcessMode.CUSTOM,
            rules=Rules(
                segmentation=Segmentation(
                    separator="\n",
                    max_tokens=1000,
                    chunk_overlap=100,
                )
            ),
        )
        assert rule.rules.segmentation.max_tokens == 1000
        assert rule.rules.segmentation.chunk_overlap == 100


class TestRetrievalConfig:
    def test_default_config(self) -> None:
        config = RetrievalConfig()
        assert config.search_method == SearchMethod.HYBRID
        assert config.top_k == 3

    def test_serialization(self) -> None:
        config = RetrievalConfig(
            search_method=SearchMethod.SEMANTIC,
            top_k=10,
            score_threshold=0.8,
            score_threshold_enabled=True,
        )
        data = config.model_dump()
        assert data["search_method"] == "semantic_search"
        assert data["top_k"] == 10


class TestEnums:
    def test_chunking_modes(self) -> None:
        assert ChunkingMode.TEXT.value == "text_model"
        assert ChunkingMode.QA.value == "qa_model"
        assert ChunkingMode.PARENT_CHILD.value == "hierarchical_model"

    def test_search_methods(self) -> None:
        assert SearchMethod.KEYWORD.value == "keyword_search"
        assert SearchMethod.HYBRID.value == "hybrid_search"

    def test_indexing_statuses(self) -> None:
        assert DocumentIndexingStatus.WAITING.value == "waiting"
        assert DocumentIndexingStatus.COMPLETED.value == "completed"
