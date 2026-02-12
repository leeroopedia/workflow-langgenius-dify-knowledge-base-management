"""
Dify Knowledge Base Management SDK.

A Python client for managing knowledge bases (datasets) in Dify,
covering the full RAG lifecycle from document upload to retrieval testing.
"""

from dify_knowledge.client import DifyKnowledgeClient
from dify_knowledge.models.dataset import ChunkingMode, DataSourceType, DatasetPermission

__all__ = [
    "DifyKnowledgeClient",
    "ChunkingMode",
    "DataSourceType",
    "DatasetPermission",
]

__version__ = "0.1.0"
