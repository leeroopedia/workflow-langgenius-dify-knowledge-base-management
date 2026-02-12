"""
Domain models for Dify knowledge base (dataset) entities.

These models mirror the Dify API's request/response types for datasets,
documents, segments, and retrieval testing.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# --- Enums ---


class DataSourceType(str, Enum):
    """Supported data source types for document ingestion."""

    FILE = "upload_file"
    NOTION = "notion_import"
    WEB = "website_crawl"


class DatasetPermission(str, Enum):
    """Access permission levels for a dataset."""

    ONLY_ME = "only_me"
    ALL_TEAM_MEMBERS = "all_team_members"
    PARTIAL_MEMBERS = "partial_members"


class ChunkingMode(str, Enum):
    """Text chunking strategies for document processing."""

    TEXT = "text_model"
    QA = "qa_model"
    PARENT_CHILD = "hierarchical_model"


class ProcessMode(str, Enum):
    """Processing mode for chunking rules."""

    CUSTOM = "custom"
    HIERARCHICAL = "hierarchical"


class DocumentIndexingStatus(str, Enum):
    """Stages of the document indexing pipeline."""

    WAITING = "waiting"
    PARSING = "parsing"
    CLEANING = "cleaning"
    SPLITTING = "splitting"
    INDEXING = "indexing"
    PAUSED = "paused"
    ERROR = "error"
    COMPLETED = "completed"


class SearchMethod(str, Enum):
    """Retrieval search methods."""

    KEYWORD = "keyword_search"
    SEMANTIC = "semantic_search"
    FULL_TEXT = "full_text_search"
    HYBRID = "hybrid_search"


# --- Nested Models ---


class Segmentation(BaseModel):
    """Chunking segmentation parameters."""

    separator: str = "\n\n"
    max_tokens: int = 500
    chunk_overlap: int | None = 50


class PreProcessingRule(BaseModel):
    """Pre-processing rule toggle."""

    id: str
    enabled: bool


class Rules(BaseModel):
    """Full processing rules for chunking."""

    pre_processing_rules: list[PreProcessingRule] = Field(default_factory=list)
    segmentation: Segmentation = Field(default_factory=Segmentation)
    parent_mode: str = "full-doc"
    subchunk_segmentation: Segmentation = Field(default_factory=Segmentation)


class ProcessRule(BaseModel):
    """Document processing rule configuration."""

    mode: ProcessMode = ProcessMode.CUSTOM
    rules: Rules = Field(default_factory=Rules)


class RetrievalConfig(BaseModel):
    """Configuration for retrieval/search behavior."""

    search_method: SearchMethod = SearchMethod.HYBRID
    top_k: int = 3
    score_threshold: float = 0.5
    score_threshold_enabled: bool = False
    reranking_enable: bool = False
    reranking_model: dict[str, Any] | None = None
    weights: dict[str, float] | None = None


class DataSourceFileInfo(BaseModel):
    """File info for file-based data sources."""

    file_ids: list[str]


class DataSourceNotionInfo(BaseModel):
    """Notion page info for Notion-based data sources."""

    workspace_id: str
    pages: list[dict[str, Any]]
    credential_id: str


class DataSourceWebInfo(BaseModel):
    """Web crawl info for web-based data sources."""

    provider: str
    job_id: str
    urls: list[str]


class DataSourceInfoList(BaseModel):
    """Union of data source info types."""

    data_source_type: DataSourceType
    file_info_list: DataSourceFileInfo | None = None
    notion_info_list: list[DataSourceNotionInfo] | None = None
    website_info_list: DataSourceWebInfo | None = None


class DataSource(BaseModel):
    """Data source specification for document creation."""

    type: DataSourceType
    info_list: DataSourceInfoList


# --- Top-Level Models ---


class DataSet(BaseModel):
    """A Dify knowledge base (dataset)."""

    id: str
    name: str
    description: str = ""
    permission: DatasetPermission = DatasetPermission.ONLY_ME
    indexing_technique: str = "high_quality"
    doc_form: ChunkingMode = ChunkingMode.TEXT
    embedding_model: str = ""
    embedding_model_provider: str = ""
    embedding_available: bool = True
    document_count: int = 0
    word_count: int = 0
    app_count: int = 0
    created_by: str = ""
    updated_at: int = 0

    class Config:
        extra = "allow"


class CreateDocumentRequest(BaseModel):
    """Request payload for creating a document in a dataset."""

    data_source: DataSource
    doc_form: ChunkingMode = ChunkingMode.TEXT
    doc_language: str = "English"
    process_rule: ProcessRule = Field(default_factory=ProcessRule)
    retrieval_model: RetrievalConfig = Field(default_factory=RetrievalConfig)
    embedding_model: str = "text-embedding-3-small"
    embedding_model_provider: str = "openai"
    indexing_technique: str | None = None


class CreateDocumentResponse(BaseModel):
    """Response from creating a document."""

    dataset: DataSet | None = None
    batch: str = ""
    documents: list[dict[str, Any]] = Field(default_factory=list)


class IndexingStatusResponse(BaseModel):
    """Status of a document's indexing pipeline."""

    id: str
    indexing_status: DocumentIndexingStatus
    processing_started_at: float | None = None
    parsing_completed_at: float | None = None
    cleaning_completed_at: float | None = None
    splitting_completed_at: float | None = None
    completed_at: float | None = None
    paused_at: float | None = None
    error: str | None = None
    stopped_at: float | None = None
    completed_segments: int = 0
    total_segments: int = 0

    @property
    def is_complete(self) -> bool:
        return self.indexing_status == DocumentIndexingStatus.COMPLETED

    @property
    def is_error(self) -> bool:
        return self.indexing_status == DocumentIndexingStatus.ERROR

    @property
    def progress_pct(self) -> float:
        if self.total_segments == 0:
            return 0.0
        return (self.completed_segments / self.total_segments) * 100


class SegmentDetail(BaseModel):
    """A text segment (chunk) within a document."""

    id: str
    position: int = 0
    document_id: str = ""
    content: str = ""
    word_count: int = 0
    tokens: int = 0
    keywords: list[str] = Field(default_factory=list)
    hit_count: int = 0
    enabled: bool = True
    status: str = "completed"
    answer: str | None = None
    child_chunks: list[dict[str, Any]] | None = None

    class Config:
        extra = "allow"


class SegmentUpdater(BaseModel):
    """Payload for updating a segment."""

    content: str
    answer: str | None = None
    keywords: list[str] | None = None
    regenerate_child_chunks: bool = False


class HitTestingRecord(BaseModel):
    """A single retrieval hit result."""

    segment: dict[str, Any] = Field(default_factory=dict)
    score: float = 0.0
    tsne_position: dict[str, float] | None = None
    child_chunks: list[dict[str, Any]] | None = None

    class Config:
        extra = "allow"


class HitTestingResponse(BaseModel):
    """Response from retrieval hit testing."""

    query: dict[str, Any] = Field(default_factory=dict)
    records: list[HitTestingRecord] = Field(default_factory=list)


class ProcessRuleResponse(BaseModel):
    """Response containing document processing rules and system limits."""

    mode: ProcessMode = ProcessMode.CUSTOM
    rules: Rules = Field(default_factory=Rules)
    limits: dict[str, Any] = Field(default_factory=dict)
