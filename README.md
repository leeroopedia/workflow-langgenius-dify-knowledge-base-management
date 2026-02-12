# Dify Knowledge Base Management

> Python SDK and CLI for managing knowledge bases in [Dify](https://github.com/langgenius/dify) — from document upload through indexing to retrieval testing.

## Overview

### What is this?

A Python client that wraps the Dify platform's knowledge base (dataset) API, letting you programmatically create knowledge bases, upload documents, configure how text is chunked and embedded, monitor the indexing pipeline, manage individual text segments, and test retrieval quality. It covers the full lifecycle of building the knowledge layer that powers Retrieval-Augmented Generation (RAG) in Dify applications.

### Why use this?

Without this SDK, managing knowledge bases requires manual interaction through the Dify web UI or crafting raw HTTP requests against undocumented internal endpoints. This project provides:

- **Typed Python models** matching Dify's domain types for datasets, documents, segments, and retrieval results
- **High-level services** that handle multi-step operations (upload file → create document → monitor indexing) in a single call
- **A CLI** for common operations without writing code
- **Configurable defaults** via YAML so you don't repeat chunking and retrieval parameters

### When to use this?

Use this workflow when you need to:

- Automate knowledge base creation as part of a CI/CD or data pipeline
- Bulk-load documents into Dify from scripts
- Programmatically tune chunking parameters and compare retrieval strategies
- Monitor indexing progress from a terminal or automation system
- Integrate knowledge base management into larger Python applications

**Example use cases:**
- Nightly sync of updated documentation into a Dify knowledge base
- A/B testing different chunking strategies on the same document set
- Automated retrieval quality checks after re-indexing

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running Dify instance with API access
- A Dify dataset API key (generated in Dify's settings)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-langgenius-dify-knowledge-base-management.git
cd workflow-langgenius-dify-knowledge-base-management
pip install -r requirements.txt
```

For development (editable install):

```bash
pip install -e ".[dev]"
```

### Basic Usage

**As a Python SDK:**

```python
from dify_knowledge import DifyKnowledgeClient

client = DifyKnowledgeClient(
    base_url="http://localhost/v1",
    api_key="dataset-your-key-here",
)

# Step 1: Create a dataset
dataset = client.datasets.create_dataset("Product Documentation")

# Step 2: Upload a document
result = client.datasets.add_document_from_file(
    dataset_id=dataset.id,
    file_path="docs/user-guide.pdf",
)

# Step 4: Wait for indexing to complete
status = client.indexing.wait_for_completion(dataset.id, result.documents[0]["id"])

# Step 6: Test retrieval
hits = client.retrieval.hit_test(
    dataset_id=dataset.id,
    query="How do I reset my password?",
)
for record in hits.records:
    print(f"Score: {record.score:.3f} | {record.segment['content'][:80]}")
```

**As a CLI:**

```bash
# Set credentials
export DIFY_API_KEY="dataset-your-key-here"
export DIFY_BASE_URL="http://localhost/v1"

# Create a dataset
python -m dify_knowledge.cli create-dataset "Product Documentation"

# Upload a document
python -m dify_knowledge.cli add-document <dataset-id> docs/user-guide.pdf

# Check indexing status
python -m dify_knowledge.cli indexing-status <dataset-id> <document-id>

# Run retrieval testing
python -m dify_knowledge.cli hit-test <dataset-id> "How do I reset my password?"
```

**Run the full workflow end-to-end:**

```bash
python scripts/run_workflow.py \
    --api-key "dataset-your-key-here" \
    --file docs/user-guide.pdf \
    --dataset-name "Product Docs" \
    --test-query "How do I reset my password?"
```

---

## Project Structure

```
workflow-langgenius-dify-knowledge-base-management/
├── README.md
├── requirements.txt
├── setup.py
├── config/
│   └── default.yaml              # Default configuration (chunking, retrieval, etc.)
├── src/
│   └── dify_knowledge/
│       ├── __init__.py            # Package exports
│       ├── client.py              # High-level unified client
│       ├── config.py              # YAML + env var configuration loader
│       ├── cli.py                 # CLI entry point
│       ├── api/
│       │   ├── __init__.py
│       │   ├── http_client.py     # Low-level HTTP client with auth
│       │   └── datasets.py        # Dataset API endpoint methods
│       ├── models/
│       │   ├── __init__.py
│       │   └── dataset.py         # Pydantic domain models
│       └── services/
│           ├── __init__.py
│           ├── documents.py       # Steps 1-2: Dataset & document management
│           ├── chunking.py        # Step 3: Chunking strategy configuration
│           ├── indexing.py        # Step 4: Indexing progress monitoring
│           ├── segments.py        # Step 5: Segment & metadata management
│           └── retrieval.py       # Step 6: Retrieval quality testing
├── scripts/
│   ├── run_workflow.py            # End-to-end workflow runner
│   ├── hit_test.py                # Retrieval testing with method comparison
│   └── manage_segments.py         # Segment browsing and management
├── tests/
│   ├── test_models.py             # Domain model tests
│   ├── test_chunking.py           # Chunking service tests
│   └── test_config.py             # Configuration loading tests
└── .gitignore
```

**Why this structure?**

The project follows a layered architecture common in Python SDK/client libraries:

- **`api/`** — Thin HTTP layer that maps 1:1 to Dify's REST endpoints (no business logic)
- **`models/`** — Pydantic models matching Dify's domain types, providing validation and IDE autocomplete
- **`services/`** — High-level services that compose API calls into workflow steps, one service per workflow step
- **`scripts/`** — Ready-to-run entry points for common tasks
- **`config/`** — YAML defaults so users don't need to repeat parameters

This separation means you can use the low-level API directly, the high-level services, or the unified client depending on your needs.

---

## Configuration

Configuration loads from three sources (later sources override earlier):

1. **`config/default.yaml`** — Shipped defaults
2. **Custom YAML file** — Passed via `--config` flag or `config_path` parameter
3. **Environment variables** — Prefixed with `DIFY_`

### Key Parameters

| Parameter | Env Variable | Default | Description |
|-----------|-------------|---------|-------------|
| `api.base_url` | `DIFY_BASE_URL` | `http://localhost/v1` | Dify API endpoint |
| `api.api_key` | `DIFY_API_KEY` | (required) | Dataset API key |
| `chunking.mode` | — | `text_model` | Default chunking mode |
| `chunking.max_tokens` | — | `500` | Max tokens per chunk |
| `chunking.chunk_overlap` | — | `50` | Token overlap between chunks |
| `retrieval.search_method` | — | `hybrid_search` | Default search strategy |
| `retrieval.top_k` | — | `3` | Number of retrieval results |
| `retrieval.score_threshold` | — | `0.5` | Minimum relevance score |
| `monitoring.poll_interval_seconds` | — | `5` | Indexing poll frequency |
| `monitoring.timeout_seconds` | — | `600` | Max wait for indexing |
| `logging.level` | `DIFY_LOG_LEVEL` | `INFO` | Log verbosity |

---

## Detailed Usage

### Step-by-Step Guide

#### Step 1: Create a Dataset

```python
dataset = client.datasets.create_dataset("My Knowledge Base")
print(f"Dataset ID: {dataset.id}")
```

#### Step 2: Upload Documents

From a local file:

```python
result = client.datasets.add_document_from_file(
    dataset_id=dataset.id,
    file_path="document.pdf",
    chunking_mode=ChunkingMode.TEXT,
)
batch_id = result.batch
document_id = result.documents[0]["id"]
```

From web URLs:

```python
result = client.datasets.add_document_from_web(
    dataset_id=dataset.id,
    urls=["https://docs.example.com/guide"],
    provider="firecrawl",
)
```

#### Step 3: Configure Chunking

```python
from dify_knowledge.services.chunking import ChunkingService

# Standard text chunking
rules = ChunkingService.build_custom_rules(
    max_tokens=1000,
    chunk_overlap=100,
    separator="\n\n",
)

# Hierarchical (parent-child) chunking
rules = ChunkingService.build_hierarchical_rules(
    parent_mode="full-doc",
    parent_max_tokens=2000,
    child_max_tokens=500,
)
```

#### Step 4: Monitor Indexing

```python
# Poll once
status = client.indexing.get_status(dataset.id, document_id)
print(f"{status.indexing_status.value}: {status.progress_pct:.1f}%")

# Wait for completion (blocking)
final = client.indexing.wait_for_completion(
    dataset.id, document_id,
    on_progress=lambda s: print(f"  {s.indexing_status.value}: {s.progress_pct:.1f}%")
)
```

#### Step 5: Manage Segments

```python
# List segments
segments = client.segments.list_segments(dataset.id, document_id, limit=10)

# Disable a segment
client.segments.disable_segment(dataset.id, document_id, segments[0].id)

# Set document metadata
client.segments.set_document_metadata(
    dataset.id, document_id,
    doc_type="web_page",
    metadata={"author": "Engineering Team", "category": "API Reference"},
)
```

#### Step 6: Test Retrieval

```python
from dify_knowledge.models.dataset import SearchMethod

# Single method test
results = client.retrieval.hit_test(
    dataset_id=dataset.id,
    query="How do I authenticate?",
    search_method=SearchMethod.HYBRID,
    top_k=5,
)

# Compare all search methods
comparison = client.retrieval.compare_search_methods(
    dataset_id=dataset.id,
    query="How do I authenticate?",
    top_k=5,
)
for method, response in comparison.items():
    print(f"{method}: {len(response.records)} results")
```

### Advanced Options

**Compare search methods from CLI:**

```bash
python scripts/hit_test.py \
    --api-key "your-key" \
    --dataset-id "your-dataset-id" \
    --query "How do I authenticate?" \
    --compare
```

**Manage segments from CLI:**

```bash
python scripts/manage_segments.py \
    --api-key "your-key" \
    --dataset-id "id" \
    --document-id "id" \
    list --limit 50
```

---

## Development

### Running Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

### Code Style

- Type hints on all function signatures
- Pydantic models for API request/response types
- Docstrings with Args/Returns sections

---

## References

- [Dify GitHub Repository](https://github.com/langgenius/dify) — Source platform
- [Dify Documentation](https://docs.dify.ai) — Official platform docs
- Source files referenced from the Dify codebase:
  - `web/service/datasets.ts` — Dataset API service layer
  - `web/models/datasets.ts` — Domain type definitions

---

## License

MIT
