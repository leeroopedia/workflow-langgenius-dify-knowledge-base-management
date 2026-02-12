#!/usr/bin/env python3
"""
Run the complete knowledge base management workflow end-to-end.

This script demonstrates all six steps of the workflow:
1. Create a dataset
2. Upload and add documents
3. Configure chunking strategy
4. Monitor indexing progress
5. Manage segments and metadata
6. Test retrieval quality

Usage:
    python scripts/run_workflow.py --api-key <key> --file docs/sample.txt
    python scripts/run_workflow.py --config config/default.yaml --file docs/sample.txt
    python scripts/run_workflow.py --help

Environment variables:
    DIFY_API_KEY      - API key for Dify authentication
    DIFY_BASE_URL     - Dify API base URL (default: http://localhost/v1)
"""

import argparse
import logging
import sys
from pathlib import Path

# Add src to path for direct script execution
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dify_knowledge.client import DifyKnowledgeClient
from dify_knowledge.models.dataset import SearchMethod
from dify_knowledge.services.chunking import ChunkingService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--base-url", default=None, help="Dify API base URL")
    parser.add_argument("--api-key", default=None, help="Dify API key")
    parser.add_argument("--config", default=None, help="Path to config YAML file")
    parser.add_argument(
        "--file",
        required=True,
        help="Path to the document file to upload",
    )
    parser.add_argument(
        "--dataset-name",
        default="My Knowledge Base",
        help="Name for the new dataset (default: 'My Knowledge Base')",
    )
    parser.add_argument(
        "--test-query",
        default=None,
        help="Query to use for retrieval testing (optional)",
    )
    args = parser.parse_args()

    # Initialize client
    client = DifyKnowledgeClient(
        base_url=args.base_url,
        api_key=args.api_key,
        config_path=args.config,
    )
    logger.info("Connected to %s", client)

    # --- Step 1: Create Dataset ---
    logger.info("=" * 60)
    logger.info("STEP 1: Creating dataset '%s'", args.dataset_name)
    logger.info("=" * 60)
    dataset = client.datasets.create_dataset(args.dataset_name)
    logger.info("Created dataset: id=%s name=%s", dataset.id, dataset.name)

    # --- Step 2: Upload and Add Document ---
    logger.info("=" * 60)
    logger.info("STEP 2: Uploading document from %s", args.file)
    logger.info("=" * 60)

    # Build custom chunking rules
    process_rule = ChunkingService.build_custom_rules(
        max_tokens=500,
        chunk_overlap=50,
        separator="\n\n",
    )

    result = client.datasets.add_document_from_file(
        dataset_id=dataset.id,
        file_path=args.file,
        process_rule=process_rule,
    )
    logger.info(
        "Document queued: batch=%s documents=%d",
        result.batch,
        len(result.documents),
    )

    if not result.documents:
        logger.error("No documents were created. Check the file format.")
        sys.exit(1)

    document_id = result.documents[0].get("id", "")

    # --- Step 3: Chunking Strategy (already configured above) ---
    logger.info("=" * 60)
    logger.info("STEP 3: Chunking strategy configured")
    logger.info("=" * 60)
    modes = ChunkingService.describe_chunking_modes()
    for mode_key, info in modes.items():
        logger.info("  %s: %s", info["name"], info["description"])

    # --- Step 4: Monitor Indexing Progress ---
    logger.info("=" * 60)
    logger.info("STEP 4: Monitoring indexing progress")
    logger.info("=" * 60)

    def on_progress(status):  # type: ignore[no-untyped-def]
        logger.info(
            "  %s: %.1f%% (%d/%d segments)",
            status.indexing_status.value,
            status.progress_pct,
            status.completed_segments,
            status.total_segments,
        )

    final_status = client.indexing.wait_for_completion(
        dataset.id, document_id, on_progress=on_progress
    )
    logger.info("Indexing complete: %s", final_status.indexing_status.value)

    # --- Step 5: Browse Segments ---
    logger.info("=" * 60)
    logger.info("STEP 5: Listing segments")
    logger.info("=" * 60)
    segments = client.segments.list_segments(dataset.id, document_id, limit=5)
    for seg in segments:
        logger.info(
            "  [%d] %d words, %d tokens: %s...",
            seg.position,
            seg.word_count,
            seg.tokens,
            seg.content[:80],
        )

    # --- Step 6: Test Retrieval Quality ---
    if args.test_query:
        logger.info("=" * 60)
        logger.info("STEP 6: Hit testing with query: '%s'", args.test_query)
        logger.info("=" * 60)
        results = client.retrieval.hit_test(
            dataset_id=dataset.id,
            query=args.test_query,
            search_method=SearchMethod.HYBRID,
            top_k=5,
        )
        logger.info("Found %d results:", len(results.records))
        for i, record in enumerate(results.records, 1):
            content = record.segment.get("content", "")[:100]
            logger.info("  [%d] score=%.4f | %s", i, record.score, content)
    else:
        logger.info("=" * 60)
        logger.info("STEP 6: Skipped (no --test-query provided)")
        logger.info("=" * 60)

    logger.info("=" * 60)
    logger.info("Workflow complete! Dataset ID: %s", dataset.id)
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
