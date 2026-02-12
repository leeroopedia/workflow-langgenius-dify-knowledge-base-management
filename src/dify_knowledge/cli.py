"""
CLI entry point for the dify-kb command.

Provides subcommands for common knowledge base operations.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from dify_knowledge.client import DifyKnowledgeClient
from dify_knowledge.models.dataset import ChunkingMode, SearchMethod

logger = logging.getLogger(__name__)


def _make_client(args: argparse.Namespace) -> DifyKnowledgeClient:
    """Build a client from CLI args."""
    return DifyKnowledgeClient(
        base_url=args.base_url,
        api_key=args.api_key,
        config_path=args.config,
    )


def cmd_create_dataset(args: argparse.Namespace) -> None:
    """Create a new dataset."""
    client = _make_client(args)
    ds = client.datasets.create_dataset(args.name)
    print(json.dumps({"id": ds.id, "name": ds.name}, indent=2))


def cmd_list_datasets(args: argparse.Namespace) -> None:
    """List existing datasets."""
    client = _make_client(args)
    datasets = client.datasets.list_datasets(page=args.page, limit=args.limit)
    items = [{"id": d.id, "name": d.name, "doc_count": d.document_count} for d in datasets]
    print(json.dumps(items, indent=2))


def cmd_add_document(args: argparse.Namespace) -> None:
    """Upload a file and add it as a document."""
    client = _make_client(args)
    mode = ChunkingMode(args.chunking_mode)
    result = client.datasets.add_document_from_file(
        dataset_id=args.dataset_id,
        file_path=args.file,
        chunking_mode=mode,
        doc_language=args.language,
    )
    print(json.dumps({
        "batch": result.batch,
        "documents": len(result.documents),
    }, indent=2))


def cmd_indexing_status(args: argparse.Namespace) -> None:
    """Check indexing status for a document."""
    client = _make_client(args)
    status = client.indexing.get_status(args.dataset_id, args.document_id)
    print(json.dumps({
        "status": status.indexing_status.value,
        "progress": f"{status.progress_pct:.1f}%",
        "completed_segments": status.completed_segments,
        "total_segments": status.total_segments,
    }, indent=2))


def cmd_wait_indexing(args: argparse.Namespace) -> None:
    """Wait for document indexing to complete."""
    client = _make_client(args)

    def on_progress(status):  # type: ignore[no-untyped-def]
        print(
            f"  {status.indexing_status.value}: "
            f"{status.progress_pct:.1f}% "
            f"({status.completed_segments}/{status.total_segments})",
            flush=True,
        )

    final = client.indexing.wait_for_completion(
        args.dataset_id, args.document_id, on_progress=on_progress
    )
    print(f"\nCompleted: {final.indexing_status.value}")


def cmd_hit_test(args: argparse.Namespace) -> None:
    """Run retrieval hit testing."""
    client = _make_client(args)
    method = SearchMethod(args.search_method)
    result = client.retrieval.hit_test(
        dataset_id=args.dataset_id,
        query=args.query,
        search_method=method,
        top_k=args.top_k,
    )
    print(f"Query: {result.query.get('content', args.query)}")
    print(f"Results: {len(result.records)}")
    for i, record in enumerate(result.records, 1):
        content = record.segment.get("content", "")[:100]
        print(f"  [{i}] score={record.score:.4f} | {content}...")


def cmd_list_segments(args: argparse.Namespace) -> None:
    """List segments in a document."""
    client = _make_client(args)
    segments = client.segments.list_segments(
        args.dataset_id, args.document_id, page=args.page, limit=args.limit
    )
    for seg in segments:
        status = "enabled" if seg.enabled else "disabled"
        print(f"  [{seg.position}] {seg.id} ({status}, {seg.word_count} words) {seg.content[:60]}...")


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="dify-kb",
        description="Dify Knowledge Base Management CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--base-url", default=None, help="Dify API base URL")
    parser.add_argument("--api-key", default=None, help="Dify API key")
    parser.add_argument("--config", default=None, help="Path to config YAML file")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # create-dataset
    p = subparsers.add_parser("create-dataset", help="Create a new dataset")
    p.add_argument("name", help="Dataset name")

    # list-datasets
    p = subparsers.add_parser("list-datasets", help="List datasets")
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--limit", type=int, default=20)

    # add-document
    p = subparsers.add_parser("add-document", help="Upload file and add as document")
    p.add_argument("dataset_id", help="Target dataset ID")
    p.add_argument("file", help="Path to file to upload")
    p.add_argument("--chunking-mode", default="text_model",
                   choices=["text_model", "qa_model", "hierarchical_model"])
    p.add_argument("--language", default="English")

    # indexing-status
    p = subparsers.add_parser("indexing-status", help="Check indexing status")
    p.add_argument("dataset_id", help="Dataset ID")
    p.add_argument("document_id", help="Document ID")

    # wait-indexing
    p = subparsers.add_parser("wait-indexing", help="Wait for indexing to complete")
    p.add_argument("dataset_id", help="Dataset ID")
    p.add_argument("document_id", help="Document ID")

    # hit-test
    p = subparsers.add_parser("hit-test", help="Run retrieval hit testing")
    p.add_argument("dataset_id", help="Dataset ID")
    p.add_argument("query", help="Test query text")
    p.add_argument("--search-method", default="hybrid_search",
                   choices=["keyword_search", "semantic_search", "full_text_search", "hybrid_search"])
    p.add_argument("--top-k", type=int, default=3)

    # list-segments
    p = subparsers.add_parser("list-segments", help="List segments in a document")
    p.add_argument("dataset_id", help="Dataset ID")
    p.add_argument("document_id", help="Document ID")
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--limit", type=int, default=20)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    commands = {
        "create-dataset": cmd_create_dataset,
        "list-datasets": cmd_list_datasets,
        "add-document": cmd_add_document,
        "indexing-status": cmd_indexing_status,
        "wait-indexing": cmd_wait_indexing,
        "hit-test": cmd_hit_test,
        "list-segments": cmd_list_segments,
    }

    handler = commands.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
